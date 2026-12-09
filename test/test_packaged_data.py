"""Packaged-data checks for installed use (issue #112).

Checkout tests alone cannot prove the wheel ships the data
files (the checkout ``data/`` always sits next to the packages),
so these also pin the pyproject/MANIFEST declarations, the
bundled-path resolution from any cwd, and the txt<->words.json
sync of the packaged copies. The fresh-venv install probe from
/tmp is the end-to-end complement reported on #112.
"""

import json
import tomllib
from pathlib import Path

import pytest

import utils.utils as utils_module
from algorithm.wordifier import Wordifier
from utils.utils import bundled_data_path, string_to_number

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_DATA_FILES = {
    "char_number_correspodence.txt",
    "google_10000_medium.txt",
    "words.json",
}

class TestPackagedData:

    @staticmethod
    def test_bundled_data_files_resolve_and_are_in_sync():
        for name in EXPECTED_DATA_FILES:
            assert bundled_data_path(name).is_file(), name
        assert string_to_number("9878SCHOOL") == "9878724665"
        txt_words = bundled_data_path(
            "google_10000_medium.txt").read_text(
                encoding="utf-8").splitlines()
        json_words = json.loads(bundled_data_path("words.json").read_text(
            encoding="utf-8"))
        assert txt_words and set(txt_words) == set(json_words)
        assert len(txt_words) == len(json_words)

    @staticmethod
    def test_pyproject_and_manifest_ship_data_files():
        config = tomllib.loads(
            (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        setuptools = config["tool"]["setuptools"]
        assert "data" in setuptools["packages"]
        assert set(setuptools["package-data"]["data"]) == \
            EXPECTED_DATA_FILES
        manifest = (ROOT / "MANIFEST.in").read_text(encoding="utf-8")
        for name in EXPECTED_DATA_FILES:
            assert f"data/{name}" in manifest

    @staticmethod
    def test_load_bundled_dictionary_converts():
        wordifier = Wordifier()
        wordifier.load_bundled_dictionary()
        assert wordifier.number_to_words("9878724665") == "9878SCHOOL"
        assert wordifier.words_to_number("9878SCHOOL") == "9878724665"

    @staticmethod
    def test_relative_dictionary_path_falls_back_to_bundled(tmp_path,
                                                            monkeypatch):
        monkeypatch.chdir(tmp_path)
        wordifier = Wordifier()
        wordifier.add_words_to_dictionary(
            "data/google_10000_medium.txt")
        assert wordifier.number_to_words("9878724665") == "9878SCHOOL"

    @staticmethod
    def test_missing_nonbundled_dictionary_still_raises(tmp_path,
                                                         monkeypatch):
        monkeypatch.chdir(tmp_path)
        wordifier = Wordifier()
        with pytest.raises(FileNotFoundError) as excinfo:
            wordifier.add_words_to_dictionary("data/nope_words.txt")
        assert "data/nope_words.txt" in str(excinfo.value)

    @staticmethod
    def test_bundled_fallback_reraises_when_bundled_missing(
            tmp_path, monkeypatch):
        import algorithm.wordifier as wordifier_module

        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(
            wordifier_module, "bundled_data_path",
            lambda name: tmp_path / "data" / name)
        with pytest.raises(FileNotFoundError):
            Wordifier().add_words_to_dictionary(
                "data/google_10000_medium.txt")

    @staticmethod
    def test_bundled_path_package_relative_fallbacks(tmp_path,
                                                      monkeypatch):
        expected_tail = Path("data") / "google_10000_medium.txt"
        # Resource lookup returns a path without the file: fall back.
        monkeypatch.setattr(utils_module, "_resource_files",
                            lambda pkg: tmp_path / "data")
        assert bundled_data_path(
            "google_10000_medium.txt").parts[-2:] == expected_tail.parts
        assert bundled_data_path("google_10000_medium.txt").is_file()

        # Resource lookup unavailable: same package-relative fallback.
        def missing_package(pkg):
            raise ModuleNotFoundError(pkg)

        monkeypatch.setattr(utils_module, "_resource_files",
                            missing_package)
        resolved = bundled_data_path("google_10000_medium.txt")
        assert resolved.parts[-2:] == expected_tail.parts
        assert resolved.is_file()
