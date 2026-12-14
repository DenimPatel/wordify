"""In-process CLI coverage (#130/#179): subprocess exit behaviour is
pinned in test_cli.py / test_cli_batch.py; these calls cover
algorithm/cli.py branches under the coverage gate. The __main__
guard is the exception: it runs via ``python -m algorithm.cli`` in a
subprocess (#218), as runpy in-process warns because this module
imports algorithm.cli at top level."""
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

from algorithm.cli import main

ROOT = Path(__file__).resolve().parent.parent


def test_single_number_and_all(capsys):
    assert main(["9878724665"]) == 0
    assert capsys.readouterr().out == "9878SCHOOL\n"
    assert main(["9878724665", "--all"]) == 0
    assert capsys.readouterr().out == "98STRAIN65\n987TRAIN65\n9878SCHOOL\n"


def test_single_no_match_prints_nothing(capsys):
    assert main(["2222222"]) == 0
    assert capsys.readouterr().out == ""


def test_single_json_shapes(capsys):
    assert main(["9878724665", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "input": "9878724665", "result": "9878SCHOOL"}
    assert main(["9878724665", "--all", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["results"] == [
        "98STRAIN65", "987TRAIN65", "9878SCHOOL"]


def test_words_plain_and_json(capsys):
    assert main(["--words", "55PIZZA"]) == 0
    assert capsys.readouterr().out == "5574992\n"
    assert main(["--words", "55PIZZA", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "input": "55PIZZA", "result": "5574992"}


def test_single_invalid_and_missing_dictionary(capsys):
    assert main(["5550100"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "cannot contain 0 or 1" in captured.err

    assert main(["9878724665", "--dictionary", "/nope/missing.txt"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "missing.txt" in captured.err


def test_custom_dictionary(capsys, tmp_path):
    dictionary = tmp_path / "words.txt"
    dictionary.write_text("school\n", encoding="utf-8")
    assert main(["9878724665", "--dictionary", str(dictionary)]) == 0
    assert capsys.readouterr().out == "9878SCHOOL\n"


def test_usage_errors_exit_2(capsys):
    for argv in ([], ["9878724665", "--words", "55PIZZA"], ["--words"],
                 ["--stdin", "9878724665"], ["--words", "55PIZZA", "--all"]):
        with pytest.raises(SystemExit) as excinfo:
            main(argv)
        assert excinfo.value.code == 2, argv
        capsys.readouterr()


def test_help_exits_0(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["--help"])
    assert excinfo.value.code == 0
    assert "usage" in capsys.readouterr().out.lower()


def test_stdin_numbers_text(capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("9878724665\n5550100\n2222222\n\n"))
    assert main(["--stdin"]) == 1
    captured = capsys.readouterr()
    assert captured.out == "9878SCHOOL\n\n"
    assert "5550100" in captured.err


def test_stdin_words_text(capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("55PIZZA\n9878SCHOOL\n"))
    assert main(["--stdin", "--words"]) == 0
    assert capsys.readouterr().out == "5574992\n9878724665\n"


def test_stdin_all_and_json(capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("9878724665\n5550100\n"))
    assert main(["--stdin", "--all", "--json"]) == 1
    entries = json.loads(capsys.readouterr().out)
    assert entries[0]["results"] == ["98STRAIN65", "987TRAIN65", "9878SCHOOL"]
    assert "error" in entries[1]


def test_stdin_empty_and_json_empty(capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("\n\n"))
    assert main(["--stdin"]) == 0
    assert capsys.readouterr().out == ""
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    assert main(["--stdin", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []


def test_stdin_custom_dictionary(capsys, monkeypatch, tmp_path):
    dictionary = tmp_path / "words.txt"
    dictionary.write_text("pizza\n", encoding="utf-8")
    monkeypatch.setattr("sys.stdin", io.StringIO("5574992\n"))
    assert main(["--stdin", "--dictionary", str(dictionary)]) == 0
    assert capsys.readouterr().out == "55PIZZA\n"


def test_stdin_all_text(capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("9878724665\n"))
    assert main(["--stdin", "--all"]) == 0
    assert capsys.readouterr().out == "98STRAIN65\n987TRAIN65\n9878SCHOOL\n"


def test_stdin_words_json(capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("55PIZZA\n"))
    assert main(["--stdin", "--words", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == [
        {"input": "55PIZZA", "result": "5574992"}]


def test_module_main_guard():
    # #218: ``python -m algorithm.cli`` is the supported __main__
    # entry point. The previous in-process runpy.run_module warned
    # (RuntimeWarning) because algorithm.cli was already in
    # sys.modules -- imported above for the main() tests.
    result = subprocess.run(
        [sys.executable, "-m", "algorithm.cli", "9878724665"],
        capture_output=True, text=True, cwd=ROOT, timeout=120,
    )
    assert result.returncode == 0
    assert result.stdout == "9878SCHOOL\n"
    assert result.stderr == ""
