import csv

import pytest

from dockscope.cli import main


def test_default_run_prints_result(capsys):
    code = main([])
    out = capsys.readouterr().out
    assert code in (0, 1)
    assert out.split()[0] in ("docked", "missed", "timeout")


def test_docked_exit_code(capsys):
    assert main(["--start", "-15", "0"]) == 0
    assert capsys.readouterr().out.startswith("docked")


def test_missed_exit_code(capsys):
    assert main(["--start", "0", "6", "--heading", "-90"]) == 1
    assert "missed" in capsys.readouterr().out


def test_several_starts(capsys):
    code = main(["--start", "-15", "0", "--start", "0", "6", "--heading", "0", "--heading", "-90"])
    out = capsys.readouterr().out.splitlines()
    assert code == 1
    assert len(out) == 2
    assert out[0].startswith("start 1") and "docked" in out[0]
    assert out[1].startswith("start 2") and "missed" in out[1]


def test_heading_count_must_match(capsys):
    assert main(["--start", "-15", "0", "--start", "-15", "2", "--heading", "0"]) == 2
    assert "dockscope:" in capsys.readouterr().err


def test_bad_cone(capsys):
    assert main(["--half-angle", "0"]) == 2
    assert "half_angle" in capsys.readouterr().err


def test_csv(tmp_path):
    out = tmp_path / "track.csv"
    assert main(["--start", "-15", "0", "--csv", str(out)]) == 0
    rows = list(csv.DictReader(out.open()))
    assert rows[0]["x"] == "-15.0000"
    assert float(rows[-1]["along"]) <= 0.5


def test_csv_several_runs_has_run_column(tmp_path):
    out = tmp_path / "track.csv"
    main(["--start", "-15", "0", "--start", "-15", "3", "--csv", str(out)])
    rows = list(csv.DictReader(out.open()))
    assert {r["run"] for r in rows} == {"1", "2"}


def test_plot(tmp_path):
    pytest.importorskip("matplotlib")
    out = tmp_path / "approach.png"
    main(["--start", "-15", "3", "--start", "-12", "-4", "--plot", str(out)])
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_plot_unwritable_path_is_an_error(tmp_path, capsys):
    pytest.importorskip("matplotlib")
    assert main(["--plot", str(tmp_path / "no" / "dir" / "a.png")]) == 2
    assert "dockscope:" in capsys.readouterr().err
