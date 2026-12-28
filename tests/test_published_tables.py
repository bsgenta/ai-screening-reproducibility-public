"""A reader of the published files has the run-level tables and no raw outputs from Elicit.
The analysis has to give that reader the numbers it gives where the raw outputs are kept."""
import importlib.util
import json
import shutil

import pandas as pd
import pytest

from conftest import ROOT
from screenrepro import additions, main_study, rq1
from screenrepro.report import check_replays
from screenrepro.runner import load_config

A, B, AGAIN, ARM = "rehearsal-A", "rehearsal-B", "rehearsal-A-again", "fresh_marks"
CONFIG = str(ROOT / "protocol" / "rehearsal.yaml")


def load_script(name):
    spec = importlib.util.spec_from_file_location(name.replace(".py", ""), ROOT / "scripts" / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def script_args(data, out):
    return ["--config", CONFIG, "--a", A, "--b", B, "--again", AGAIN, "--runs", "6", "--id-column", "Title",
            "--data", str(data), "--out", str(out)]


@pytest.fixture(scope="module")
def author(tmp_path_factory):
    """Where the raw outputs are kept: the rehearsal's data folder, after the scripts that
    write the paper-by-paper table and the two tables made for publication."""
    out = tmp_path_factory.mktemp("rehearsal")
    load_script("rehearse.py").rehearse(out, runs=6, sims=5, ns=(5,), log=lambda *_: None)
    data = out / "data"
    assert load_script("09_additions.py").main(script_args(data, out / "reports" / "additions")) == 0
    assert load_script("11_publish_checks.py").main(["--data", str(data), "--id-column", "Title"]) == 0
    return data


@pytest.fixture
def reader(author, tmp_path):
    """What is published: the folder of tables, and neither raw outputs nor the lookup of titles."""
    shutil.copytree(author / "derived", tmp_path / "data" / "derived")
    return tmp_path / "data"


@pytest.fixture
def cfg():
    return load_config(CONFIG)


def dois(path):
    return rq1.doi_identity(pd.read_csv(path, dtype=str, keep_default_na=False))


def test_the_published_checks_are_what_check_replays_found(author, reader):
    published = json.loads((reader / "derived" / main_study.PUBLISHED_CHECKS).read_text())
    assert sorted(published["labels"]) == [A, AGAIN, B] and published["id_column"] == "Title"
    for label in (A, B, AGAIN):
        found = main_study.plain(check_replays(author / "raw", label, ARM, id_column="Title"))
        assert main_study.replay_checks(reader / "raw", label, ARM, "Title") == found
        assert main_study.replay_checks(reader / "raw", label, ARM, "Title", reader / "derived") == found
        assert main_study.replay_checks(author / "raw", label, ARM, "Title") == check_replays(
            author / "raw", label, ARM, id_column="Title")               # where the raw outputs are, they are read

    def leaves(value):
        if isinstance(value, dict):
            for v in value.values():
                yield from leaves(v)
        elif isinstance(value, list):
            for v in value:
                yield from leaves(v)
        else:
            yield value
    # run numbers, times, counts and names of labels, arms and versions: nothing long enough to be a text of Elicit's
    assert all(v is None or isinstance(v, (bool, int, float)) or len(v) <= 40 for v in leaves(published["labels"]))


def test_the_published_dois_are_those_of_the_papers_in_the_tables(author, reader):
    table = pd.read_csv(reader / "derived" / "dois.csv", dtype=str, keep_default_na=False)
    assert list(table.columns) == ["key", "doi"]                          # no title and no year
    keys = set(pd.read_csv(reader / "derived" / "decisions.csv", dtype=str)["key"])
    keys |= set(pd.read_csv(reader / "derived" / "candidates.csv", dtype=str)["key"])
    assert set(table["key"]) == keys and table["key"].is_unique
    private = dois(author / "private" / "papers.csv")
    assert dois(reader / "derived" / "dois.csv") == {key: private[key] for key in keys}


def test_the_registered_analysis_is_the_same_without_the_raw_outputs(author, reader, cfg):
    assert not (reader / "raw").exists() and not (reader / "private").exists()
    kept = main_study.analyse(author / "derived", author / "raw", cfg, A, B, AGAIN, planned=6, id_column="Title",
                              dois=dois(author / "private" / "papers.csv"))
    read = main_study.analyse(reader / "derived", reader / "raw", cfg, A, B, AGAIN, planned=6, id_column="Title",
                              dois=dois(reader / "derived" / "dois.csv"))
    assert read == kept
    q = read["questions"][0]
    assert q["rq1"]["tested"] and q["rq1"]["checks"]["shared_doi"]["done"] and q["rq4"]["identical"] == 6
    assert [q["periods"][name]["replays"] for name in ("A", "B")] == [0, 0] and q["rq4"]["sent_again"] == 6


def test_the_additions_are_the_same_without_the_raw_outputs(author, reader, cfg):
    kept, kept_table = additions.analyse(author / "derived", author / "raw", cfg, A, B, AGAIN, planned=6,
                                         id_column="Title")
    read, read_table = additions.analyse(reader / "derived", reader / "raw", cfg, A, B, AGAIN, planned=6,
                                         id_column="Title")
    assert read == kept and read["questions"][0]["repeats"]["repeats"] == 6
    pd.testing.assert_frame_equal(read_table, kept_table, check_dtype=False)
    assert list(read_table.columns) == list(kept_table.columns) and len(read_table) == 900


def test_the_scripts_write_the_same_reports_without_the_raw_outputs(author, reader, tmp_path, capsys):
    table = reader / "derived" / "repeats_by_paper.csv"
    before = table.read_bytes()
    for name, script in (("main_study", "08_main_report.py"), ("additions", "09_additions.py")):
        run = load_script(script).main
        assert run(script_args(author, tmp_path / "kept" / name)) == 0
        assert run(script_args(reader, tmp_path / "read" / name)) == 0
        for ending in (".md", ".json"):
            assert (tmp_path / "read" / name).with_suffix(ending).read_bytes() == \
                (tmp_path / "kept" / name).with_suffix(ending).read_bytes()
    assert "Paper-by-paper table: read from" in capsys.readouterr().out
    assert table.read_bytes() == before                                   # read, and not written again


def test_without_raw_outputs_and_without_the_published_tables_the_analysis_stops(reader, cfg):
    derived = reader / "derived"
    assert main_study.tables_are_current(derived, reader / "raw", [A, B, AGAIN])   # nothing to compare them with
    with pytest.raises(main_study.Incomplete, match="no checks for the label"):
        main_study.replay_checks(reader / "raw", "another-label", ARM, "Title")
    (derived / additions.PUBLISHED_REPEATS).unlink()
    with pytest.raises(main_study.Incomplete, match="cannot be compared paper by paper"):
        additions.analyse(derived, reader / "raw", cfg, A, B, AGAIN, planned=6, id_column="Title")
    main_study.analyse(derived, reader / "raw", cfg, A, B, AGAIN, planned=6, id_column="Title")   # this one needs it not
    (derived / main_study.PUBLISHED_CHECKS).unlink()
    with pytest.raises(main_study.Incomplete, match="cannot be checked for replays"):
        main_study.analyse(derived, reader / "raw", cfg, A, B, AGAIN, planned=6, id_column="Title")
    assert load_script("08_main_report.py").main(script_args(reader, reader / "out")) == 2
    assert load_script("11_publish_checks.py").main(["--data", str(reader)]) == 2   # it is run where the raw outputs are
