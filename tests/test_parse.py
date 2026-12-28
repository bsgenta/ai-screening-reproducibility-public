import json

import pandas as pd
import pytest

from screenrepro.parse import (Batch, ParseError, build_derived, detect_columns, normalise_decision,
                               paper_key, parse_export, parse_search_run, resolve_keys)


def test_paper_key_precedence_and_normalisation():
    assert paper_key("https://doi.org/10.1000/ABC", "123", "e1", "T", 2020) == "doi:10.1000/abc"
    assert paper_key("10.1000/abc") == paper_key(" DOI:10.1000/ABC ") == "doi:10.1000/abc"
    assert paper_key("http://dx.doi.org/10.1000/abc") == "doi:10.1000/abc"
    assert paper_key(None, "12345.0", "e1") == "pmid:12345"
    assert paper_key("", "nan", "e1", "T") == "elicit:e1"
    assert paper_key(None, None, None, "Smart Homes: A Review!", "2019.0") == "title:smart homes a review|2019"
    assert paper_key(None, None, None, "  ", None) is None


def write_csv(path, header, rows):
    pd.DataFrame(rows, columns=header).to_csv(path, index=False)
    return path


def test_search_reply_is_parsed_in_rank_order(tmp_path):
    papers = [{"elicitId": "e1", "title": "A", "year": 2019, "doi": "10.1/a", "pmid": None},
              {"elicitId": "e2", "title": "B", "year": 2020, "doi": None, "pmid": "77"},
              {"elicitId": "e3", "title": "C", "year": 2021, "doi": None, "pmid": None}]
    (tmp_path / "response.json").write_text(json.dumps({"papers": papers, "warnings": []}))
    rows = parse_search_run(tmp_path)
    assert [r["key"] for r in rows] == ["elicit:e1", "elicit:e2", "elicit:e3"]
    assert [r["rank"] for r in rows] == [1, 2, 3] and all(r["included"] == 1 for r in rows)


@pytest.mark.parametrize("header, values, expected", [
    (["Title", "DOI", "Screening decision"], ["Include", "Exclude"], [1, 0]),
    (["Title", "DOI", "Abstract screening decision"], ["Included", "Excluded"], [1, 0]),
    (["Title", "DOI", "Included"], ["Yes", "No"], [1, 0]),
    (["Title", "DOI", "Decision"], ["TRUE", "FALSE"], [1, 0]),
])
def test_common_decision_layouts_are_recognised(tmp_path, header, values, expected):
    path = write_csv(tmp_path / "screen.csv", header,
                     [["Paper one", "10.1/a", values[0]], ["Paper two", "10.1/b", values[1]]])
    rows, cols = parse_export(path)
    assert [r["included"] for r in rows] == expected
    assert cols["decision"] == header[2] and rows[0]["key"] == "doi:10.1/a"


ELICIT_SCREEN_COLUMNS = [      # as exported by Elicit on 12 November 2026
    "Paper ID", "Title", "Abstract", "Authors", "DOI", "DOI link", "Venue", "Citation count", "Year",
    "Assesses effectiveness", 'Reasoning for "Assesses effectiveness"', "Screening judgement",
    'Reasoning for "Screening judgement"', "Criteria not met", "Exclusion reason", "Relevance rating (0-5)"]


def test_elicits_real_screening_layout_is_read(tmp_path):
    rows_in = [
        ["ss-1", "Paper one", "abstract", "A. Author", "10.1/a", "https://doi.org/10.1/a", "J", "3", "2016",
         "maybe", "because", "Include", "because", "", "", "3.8"],
        ["PUBMED-2", "Paper two", "abstract", "B. Author", "", "", "J", "0", "2010",
         "no", "because", "Exclude", "because", "Assesses effectiveness", "Assesses effectiveness", "0.6"],
    ]
    path = write_csv(tmp_path / "screen.csv", ELICIT_SCREEN_COLUMNS, rows_in)
    for cfg in (None, {"columns": {"decision": "Screening judgement", "score": "Relevance rating (0-5)",
                                   "elicit_id": "Paper ID", "doi": "DOI", "title": "Title", "year": "Year"},
                       "decision_map": {"Include": 1, "Exclude": 0}}):
        rows, cols = parse_export(path, cfg)
        assert cols["decision"] == "Screening judgement" and cols["score"] == "Relevance rating (0-5)"
        assert cols["elicit_id"] == "Paper ID" and cols["doi"] == "DOI"        # not "DOI link"
        assert [(r["included"], r["score"], r["elicit_id"]) for r in rows] == [(1, "3.8", "ss-1"), (0, "0.6", "PUBMED-2")]
    resolve_keys(rows)
    assert [r["key"] for r in rows] == ["elicit:ss-1", "elicit:PUBMED-2"]


def test_a_stray_nul_character_in_elicits_text_does_not_break_reading(tmp_path):
    path = tmp_path / "screen.csv"
    path.write_bytes('Paper ID,Title,Screening judgement,Reasoning\r\n'
                     'ss-1,One,Include,"aged \u226565\x00years, living at home"\r\n'
                     'ss-2,Two,Exclude,"plain"\r\n'.encode("utf-8"))
    rows, _ = parse_export(path)
    assert [(r["elicit_id"], r["included"]) for r in rows] == [("ss-1", 1), ("ss-2", 0)]


def test_unknown_layouts_stop_with_instructions(tmp_path):
    path = write_csv(tmp_path / "screen.csv", ["Title", "DOI", "Verdict"], [["P", "10.1/a", "keep"]])
    with pytest.raises(ParseError, match="Could not tell which column"):
        parse_export(path)
    with pytest.raises(ParseError, match="Unrecognised decision values"):
        parse_export(path, {"columns": {"decision": "Verdict"}})
    rows, _ = parse_export(path, {"columns": {"decision": "Verdict"}, "decision_map": {"keep": 1, "drop": 0}})
    assert rows[0]["included"] == 1
    with pytest.raises(ParseError, match="the export's columns are"):
        parse_export(path, {"columns": {"decision": "Nope"}})


def test_listing_threshold_and_maybe(tmp_path):
    path = write_csv(tmp_path / "screen.csv", ["Title", "Year", "Screening score", "Decision"],
                     [["A", "2020", "0.9", "maybe"], ["B", "2021", "0.2", "exclude"]])
    assert [r["included"] for r in parse_export(path)[0]] == [0, 0]
    assert [r["included"] for r in parse_export(path, {"maybe_included": True})[0]] == [1, 0]
    assert [r["included"] for r in parse_export(path, {"included_only": True})[0]] == [1, 1]
    rows, _ = parse_export(path, {"include_if_score_at_least": 0.5})
    assert [r["included"] for r in rows] == [1, 0] and rows[0]["key"] == "title:a|2020"
    assert [r["included"] for r in parse_export(path, listing=True)[0]] == [1, 1]


def test_rows_without_any_identifier_are_an_error(tmp_path):
    path = write_csv(tmp_path / "screen.csv", ["Notes", "Decision"], [["x", "include"]])
    with pytest.raises(ParseError, match="no DOI, PubMed id, Elicit id or title"):
        parse_export(path)


def test_a_bare_id_column_is_not_trusted_as_a_paper_id():
    cols = detect_columns(["ID", "Title", "Decision"])
    assert cols["elicit_id"] is None and cols["title"] == "Title"


def test_normalise_decision():
    assert normalise_decision("Screened in") == 1 and normalise_decision("excluded") == 0
    assert normalise_decision("likely") is None
    assert normalise_decision("likely", {"likely": 1}) == 1


def test_a_run_that_included_nothing_still_counts():
    table = pd.DataFrame({"run": [1, 1, 3], "key": ["a", "b", "a"], "included": [1, 0, 1]})
    info = pd.DataFrame({"run": [1, 2, 3], "status": ["completed"] * 3})
    assert Batch("L", "arm", [1, 2, 3], table, info).sets() == [{"a"}, set(), {"a"}]
    empty = pd.DataFrame(columns=["run", "key", "included"])
    assert Batch("L", "arm", [1, 2], empty, info).sets() == [set(), set()]


def test_paper_identity():
    rows = [
        {"doi": "10.1/A", "elicit_id": "e1", "title": "T one", "year": 2020},      # full record
        {"doi": None, "elicit_id": "e1", "title": "T one", "year": 2020},          # same record, DOI missing this time
        {"doi": "10.1/a", "elicit_id": "e9", "title": "Something else", "year": 2019},  # other record, same DOI
        {"doi": None, "pmid": "55", "elicit_id": "e2", "title": "T two", "year": 2021},
        {"doi": "10.2/B", "elicit_id": None, "title": "T three", "year": 2018},    # export rows without Elicit ids:
        {"doi": "10.2/b", "pmid": "77", "elicit_id": None, "title": "T three", "year": 2018},   # linked by DOI
        {"doi": None, "pmid": "77", "elicit_id": None, "title": "T three", "year": 2018},       # linked by PubMed id
        {"doi": None, "elicit_id": None, "title": "T one", "year": 2020},          # title only: kept apart
        {"doi": None, "elicit_id": None, "title": "", "year": None},               # nothing to go on
    ]
    n_title, n_shared = resolve_keys(rows)
    # an Elicit id decides: the same record is one paper, different records are different papers
    assert [r["key"] for r in rows] == ["elicit:e1", "elicit:e1", "elicit:e9", "elicit:e2",
                                        "doi:10.2/b", "doi:10.2/b", "doi:10.2/b", "title:t one|2020", None]
    # the looser view merges everything that shares a DOI or PubMed id
    assert [r["key_linked"] for r in rows] == ["doi:10.1/a", "doi:10.1/a", "doi:10.1/a", "pmid:55",
                                               "doi:10.2/b", "doi:10.2/b", "doi:10.2/b", "title:t one|2020", None]
    assert (n_title, n_shared) == (1, 2)


def test_a_paper_whose_doi_comes_and_goes_is_not_counted_as_two(tmp_path):
    def store(run, papers):
        d = tmp_path / "L" / "arm" / f"run-{run:03d}"
        d.mkdir(parents=True)
        (d / "response.json").write_text(json.dumps({"papers": papers}))
        (d / "meta.json").write_text(json.dumps({"label": "L", "arm": "arm", "kind": "search", "run": run,
                                                 "status": "completed"}))
    store(1, [{"elicitId": "e1", "title": "A", "year": 2020, "doi": "10.1/a"}])
    store(2, [{"elicitId": "e1", "title": "A", "year": 2020, "doi": None}])
    tables = build_derived(tmp_path, {"arms": {}}, log=lambda *_: None)
    assert list(tables["decisions"]["key"]) == ["elicit:e1", "elicit:e1"]
    assert list(tables["decisions"]["key_linked"]) == ["doi:10.1/a", "doi:10.1/a"]
    assert len(tables["papers"]) == 1 and tables["papers"].iloc[0]["doi"] == "10.1/a"
    assert list(tables["runs"]["n_included"]) == [1, 1]
