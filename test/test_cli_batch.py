"""wordify CLI batch stdin / JSON / exit-code contract (#179)."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run_cli(*args, stdin=None):
    return subprocess.run(
        [sys.executable, "-m", "algorithm.cli", *args],
        input=stdin, capture_output=True, text=True, cwd=ROOT, timeout=120,
    )


def test_stdin_batch_numbers_preserve_order_and_align():
    result = run_cli("--stdin", stdin="9878724665\n2222222\n5574992\n")
    assert result.returncode == 0
    assert result.stdout == "9878SCHOOL\n\n55PIZZA\n"
    assert result.stderr == ""


def test_stdin_batch_error_continues_and_exits_1():
    result = run_cli("--stdin", stdin="9878724665\n5550100\n5574992\n")
    assert result.returncode == 1
    assert result.stdout == "9878SCHOOL\n55PIZZA\n"
    assert "5550100" in result.stderr
    assert "cannot contain 0 or 1" in result.stderr
    assert "Traceback" not in result.stderr


def test_stdin_blank_lines_skipped():
    result = run_cli("--stdin", stdin="\n\n9878724665\n\n")
    assert result.returncode == 0
    assert result.stdout == "9878SCHOOL\n"


def test_stdin_words_mode():
    result = run_cli("--stdin", "--words", stdin="55PIZZA\n9878SCHOOL\n")
    assert result.returncode == 0
    assert result.stdout == "5574992\n9878724665\n"


def test_stdin_all_mode():
    result = run_cli("--stdin", "--all", stdin="9878724665\n")
    assert result.returncode == 0
    assert result.stdout == "98STRAIN65\n987TRAIN65\n9878SCHOOL\n"


def test_stdin_number_and_positional_conflict_is_usage_error():
    result = run_cli("--stdin", "9878724665", stdin="5574992\n")
    assert result.returncode == 2
    assert result.stdout == ""


def test_single_json_shapes():
    result = run_cli("9878724665", "--json")
    assert result.returncode == 0
    assert json.loads(result.stdout) == {"input": "9878724665", "result": "9878SCHOOL"}

    result = run_cli("9878724665", "--all", "--json")
    assert result.returncode == 0
    assert json.loads(result.stdout) == {
        "input": "9878724665",
        "results": ["98STRAIN65", "987TRAIN65", "9878SCHOOL"],
    }

    result = run_cli("--words", "55PIZZA", "--json")
    assert result.returncode == 0
    assert json.loads(result.stdout) == {"input": "55PIZZA", "result": "5574992"}


def test_batch_json_array_with_error_entry():
    result = run_cli("--stdin", "--json", stdin="9878724665\n5550100\n")
    assert result.returncode == 1
    entries = json.loads(result.stdout)
    assert entries[0] == {"input": "9878724665", "result": "9878SCHOOL"}
    assert entries[1]["input"] == "5550100"
    assert "cannot contain 0 or 1" in entries[1]["error"]


def test_stdin_custom_dictionary(tmp_path):
    dictionary = tmp_path / "words.txt"
    dictionary.write_text("pizza\n", encoding="utf-8")
    result = run_cli("--stdin", "--dictionary", str(dictionary), stdin="5574992\n")
    assert result.returncode == 0
    assert result.stdout == "55PIZZA\n"
