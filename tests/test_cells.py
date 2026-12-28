import importlib.util
import json

import pytest

from conftest import ROOT
from screenrepro.report import compare_cells, render_cells

HEADER = 'Paper ID,Title,Year,Older adults,"Reasoning for ""Older adults""",Screening judgement\n'


def write(path, rows, header=HEADER):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((header + "".join(rows)).encode("utf-8"))
    return path


ROW1 = 'P1,First paper,2010,yes,"Aged 70, at home.",Include\n'
ROW2 = 'P2,Second paper,2012,no,Nursing home residents.,Exclude\n'
ROW3 = 'P3,Third paper,2015,maybe,Age not stated.,Include\n'


def test_a_replay_agrees_in_every_cell(tmp_path):
    a = write(tmp_path / "a.csv", [ROW1, ROW2, ROW3])
    b = write(tmp_path / "b.csv", [ROW1, ROW2, ROW3])
    c = compare_cells(a, b)
    assert c["same_file"] and c["every_cell_same"]
    assert all(col["same"] == col["compared"] == 3 for col in c["columns"])
    assert "identical byte for byte" in render_cells(c)


def test_a_fresh_judgment_differs_in_elicits_columns_only(tmp_path):
    a = write(tmp_path / "a.csv", [ROW1, ROW2, ROW3])
    b = write(tmp_path / "b.csv", [
        'P1,First paper,2010,yes,Participants were 70 and lived at home.,Include\n',
        ROW2,
        'P3,Third paper,2015,no,No ages are given.,Exclude\n',
    ])
    c = compare_cells(a, b)
    by = {col["column"]: col for col in c["columns"]}
    assert not c["same_file"] and not c["every_cell_same"]
    assert by["Title"]["same"] == 3 and by["Title"]["kind"] == "paper"
    assert by["Older adults"]["same"] == 2 and by["Older adults"]["kind"] == "elicit"
    assert by['Reasoning for "Older adults"']["same"] == 1
    assert by["Screening judgement"]["same"] == 2
    text = render_cells(c, "run one", "run two")
    assert "| Screening judgement | 2 | 3 | 67% |" in text
    assert "Nursing home" not in text and "First paper" not in text       # counts only, none of the text


def test_row_order_does_not_matter_and_unmatched_papers_and_columns_are_reported(tmp_path):
    a = write(tmp_path / "a.csv", [ROW1, ROW2, ROW3])
    b = write(tmp_path / "b.csv", ['P2,Second paper,2012,no,Exclude,x\n', 'P1,First paper,2010,yes,Include,y\n'],
              header="Paper ID,Title,Year,Older adults,Screening judgement,Extra\n")
    c = compare_cells(a, b)
    assert (c["papers_a"], c["papers_b"], c["papers_in_both"]) == (3, 2, 2)
    assert c["columns_only_in_a"] == ['Reasoning for "Older adults"'] and c["columns_only_in_b"] == ["Extra"]
    assert all(col["same"] == col["compared"] == 2 for col in c["columns"])
    assert not c["every_cell_same"]
    assert "Columns only in B: `Extra`" in render_cells(c)


def stored_run(raw, label, arm, number, question, rows, started, search="q", status="completed"):
    """A stored screening run written by hand, as the runner would have left it."""
    run_dir = raw / label / arm / f"run-{number:03d}"
    write(run_dir / "exports" / "screen.csv", rows)
    body = {"researchQuestion": question, "searches": [{"query": search}],
            "abstractScreening": {"depth": "thorough", "criteria": [{"name": "Older adults", "instructions": "x."}]}}
    (run_dir / "request.json").write_text(json.dumps(body))
    (run_dir / "meta.json").write_text(json.dumps({"status": status, "started_utc": started, "duration_s": 300,
                                                    "version": question[-3:]}))


def test_a_new_text_is_checked_against_every_earlier_run_of_the_same_search(tmp_path):
    from screenrepro.report import check_replays, render_replays
    raw = tmp_path / "raw"
    reworded = ['P1,First paper,2010,yes,Participants were 70 and lived at home.,Include\n',
                'P2,Second paper,2012,no,All lived in a nursing home.,Exclude\n',
                'P3,Third paper,2015,no,No ages are given.,Exclude\n']
    stored_run(raw, "pilot", "arm", 1, "Does it work?", [ROW1, ROW2, ROW3], "2026-11-12T10:00:00Z")
    stored_run(raw, "pilot", "arm", 2, "Does it work", reworded, "2026-11-12T11:00:00Z")
    # another search: never compared, whatever it holds
    stored_run(raw, "pilot", "other", 1, "Something else?", [ROW1, ROW2, ROW3], "2026-11-12T12:00:00Z", search="z")
    # the main batch: one fresh judgment (one short reasoning happens to match an earlier run), and
    # one new text that came back with the first run's answer, its rows in another order
    fresh = [ROW1, 'P2,Second paper,2012,no,Residents of a care home.,Exclude\n',
             'P3,Third paper,2015,maybe,The abstract gives no ages.,Include\n']
    stored_run(raw, "main-A", "arm", 1, "Does it work!", fresh, "2026-11-16T10:00:00Z")
    stored_run(raw, "main-A", "arm", 2, "Does it work.", [ROW3, ROW1, ROW2], "2026-11-16T10:10:00Z")
    stored_run(raw, "main-A", "arm", 3, "Does it work;", [ROW1], "2026-11-16T10:20:00Z", status="failed")

    rows = check_replays(raw, "main-A")
    assert [row["run"] for row in rows] == [1, 2] and all(row["first"] is None for row in rows)
    assert rows[0]["closest"] == {"label": "pilot", "arm": "arm", "run": 1, "same": 1, "compared": 3}
    assert rows[0]["replay_of_other_text"] is False                # one of three: not more than half
    assert rows[1]["closest"] == {"label": "pilot", "arm": "arm", "run": 1, "same": 3, "compared": 3}
    assert rows[1]["replay_of_other_text"] is True
    text = render_replays(rows, "main-A")
    assert "at most 1 of 3 reasoning texts the same as any earlier run" in text
    assert "**REPLAY of `pilot/arm` run 1**" in text and "1 of 2 runs that sent a text for the first time" in text
    assert "**1 replayed an earlier answer.**" in text and "nursing home" not in text and "care home" not in text

    # the pilot's own runs: the first has nothing earlier, the second is a fresh judgment
    pilot = check_replays(raw, "pilot", arm="arm")
    assert pilot[0]["closest"] is None and pilot[0]["replay_of_other_text"] is False
    assert pilot[1]["closest"]["same"] == 0 and pilot[1]["replay_of_other_text"] is False
    text = render_replays(pilot, "pilot")
    assert "fresh judgment: first time this text was sent, and at most 0 of 3 reasoning texts" in text
    assert "1 of 1 runs that sent a text for the first time" in text and "replayed an earlier answer" not in text


def test_a_stray_nul_character_does_not_break_the_comparison(tmp_path):
    a = write(tmp_path / "a.csv", ['P1,First paper,2010,yes,Aged ≥65\x00years.,Include\n'])
    b = write(tmp_path / "b.csv", ['P1,First paper,2010,yes,Aged ≥65\x00years.,Include\n'])
    assert compare_cells(a, b)["every_cell_same"]


def test_problems_are_reported_in_words(tmp_path):
    a = write(tmp_path / "a.csv", [ROW1])
    with pytest.raises(ValueError, match="no column 'Paper ID'"):
        compare_cells(a, write(tmp_path / "b.csv", ["x,y\n"], header="id,Title\n"))
    with pytest.raises(ValueError, match="more than once"):
        compare_cells(a, write(tmp_path / "c.csv", [ROW1, ROW1]))


def test_the_script_finds_the_runs_and_saves_counts(tmp_path, capsys):
    spec = importlib.util.spec_from_file_location("cells", ROOT / "scripts" / "05_compare_cells.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    data = tmp_path / "data"
    for run, rows in ((1, [ROW1, ROW2]), (2, [ROW1, ROW2])):
        run_dir = data / "raw" / "pilot-A" / "review" / f"run-{run:03d}"
        write(run_dir / "exports" / "screen.csv", rows)
        (run_dir / "meta.json").write_text(json.dumps({"started_utc": "2026-11-12T19:00:00Z", "duration_s": 112.4}))
    code = module.main(["--a", "pilot-A:review", "--b", "pilot-A:review:2", "--data", str(data),
                        "--out", str(tmp_path / "reports")])
    assert code == 0
    saved = (tmp_path / "reports" / "cells__pilot-A__review__run1__vs__pilot-A__review__run2.md").read_text()
    assert "identical byte for byte" in saved and "took 112 seconds" in saved
    assert "First paper" not in saved
    # a run that does not exist is explained, not a traceback
    assert module.main(["--a", "pilot-A:review:1", "--b", "pilot-A:review:9", "--data", str(data),
                        "--out", str(tmp_path / "reports")]) == 2
    assert "Cannot compare" in capsys.readouterr().out
