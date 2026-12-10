"""wordify CLI subprocess behaviour (#130)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "algorithm.cli", *args],
        capture_output=True, text=True, cwd=ROOT, timeout=120,
    )


def test_number_mode_canonical():
    result = run_cli("9878724665")
    assert result.returncode == 0
    assert result.stdout == "9878SCHOOL\n"
    assert result.stderr == ""


def test_words_mode_canonical():
    result = run_cli("--words", "55PIZZA")
    assert result.returncode == 0
    assert result.stdout == "5574992\n"


def test_all_mode_lists_every_wordification():
    result = run_cli("9878724665", "--all")
    assert result.returncode == 0
    assert result.stdout == "98STRAIN65\n987TRAIN65\n9878SCHOOL\n"


def test_no_match_prints_nothing_exit_zero():
    result = run_cli("2222222")
    assert result.returncode == 0
    assert result.stdout == ""


def test_invalid_inputs_friendly_errors_no_traceback():
    cases = [
        (("55PIZZA",), "digits"),
        (("98787246651234",), "at most 13"),
        (("5550100",), "cannot contain 0 or 1"),
        (("--words", ""), None),
    ]
    for args, needle in cases:
        result = run_cli(*args)
        assert result.returncode != 0, (args, result.returncode)
        assert result.stdout == "", (args, result.stdout)
        assert "Traceback" not in result.stderr, (args, result.stderr)
        if needle:
            assert needle in result.stderr, (args, result.stderr)


def test_no_args_and_help():
    result = run_cli()
    assert result.returncode != 0
    assert result.stdout == ""
    assert "usage" in result.stderr.lower()

    result = run_cli("--help")
    assert result.returncode == 0
    assert "usage" in result.stdout.lower()


def test_custom_dictionary(tmp_path):
    dictionary = tmp_path / "words.txt"
    dictionary.write_text("school\n", encoding="utf-8")
    result = run_cli("9878724665", "--dictionary", str(dictionary))
    assert result.returncode == 0
    assert result.stdout == "9878SCHOOL\n"

    result = run_cli("9878724665", "--dictionary", str(tmp_path / "missing.txt"))
    assert result.returncode != 0
    assert result.stdout == ""
    assert "missing.txt" in result.stderr
    assert "Traceback" not in result.stderr
