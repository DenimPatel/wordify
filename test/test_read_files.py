"""
Testing module for data loading functions
"""
import builtins

import pytest
import utils.utils as utils_module
from utils.utils import read_string_to_number_mapping, string_to_number

class TestReadStringToNumber:
    """
    Test to check mapping from character to number
    """
    @staticmethod
    def test_read_string():
        """
        Test function to check character to number mapping
        """
        mapping = read_string_to_number_mapping()
        assert mapping["A"] == '2' and mapping["C"] == '2' and mapping["C"] == '2'
        assert mapping["D"] == '3' and mapping["E"] == '3' and mapping["F"] == '3'
        assert mapping["G"] == '4' and mapping["H"] == '4' and mapping["I"] == '4'
        assert mapping["J"] == '5' and mapping["K"] == '5' and mapping["L"] == '5'
        assert mapping["M"] == '6' and mapping["N"] == '6' and mapping["O"] == '6'
        assert mapping["P"] == '7' and mapping["Q"] == '7' and mapping["R"] == '7' \
            and mapping["S"] == '7'
        assert mapping["T"] == '8' and mapping["U"] == '8' and mapping["V"] == '8'
        assert mapping["W"] == '9' and mapping["X"] == '9' and mapping["Y"] == '9' \
            and mapping["Z"] == '9'

    @staticmethod
    def test_read_string_invalid():
        """
        Test: read string to number: invalid input: numeric
        """
        mapping = read_string_to_number_mapping()
        with pytest.raises(KeyError):
            assert mapping["3"]

    @staticmethod
    def test_read_string_invalid2():
        """
        Test: read string to number: invalid input: symbol
        """
        mapping = read_string_to_number_mapping()
        with pytest.raises(KeyError):
            assert mapping["-"]

    @staticmethod
    def test_read_string_skips_blank_lines(tmp_path, monkeypatch):
        """
        Blank/whitespace-only lines (incl. trailing blank line) are
        skipped, not an unpacking error (issue #72 criterion 1).
        """
        mapping_file = tmp_path / "mapping.txt"
        mapping_file.write_bytes(b"A 2\n\n   \n\t\nB 2\n\n")
        monkeypatch.setattr(utils_module, "_MAPPING_FILE", mapping_file)
        assert read_string_to_number_mapping() == {"A": "2", "B": "2"}

    @staticmethod
    def test_read_string_crlf_matches_lf(tmp_path, monkeypatch):
        """
        CRLF mapping files load identically to LF (#72 criterion 1).
        """
        lf_file = tmp_path / "mapping_lf.txt"
        crlf_file = tmp_path / "mapping_crlf.txt"
        lf_file.write_bytes(b"A 2\nB 2\n")
        crlf_file.write_bytes(b"A 2\r\nB 2\r\n\r\n   \r\n")
        monkeypatch.setattr(utils_module, "_MAPPING_FILE", lf_file)
        lf_mapping = read_string_to_number_mapping()
        monkeypatch.setattr(utils_module, "_MAPPING_FILE", crlf_file)
        crlf_mapping = read_string_to_number_mapping()
        assert crlf_mapping == lf_mapping == {"A": "2", "B": "2"}

    @staticmethod
    def test_read_string_utf8(tmp_path, monkeypatch):
        """
        Mapping file is decoded as utf-8 (#72 criterion 2): a
        non-ASCII key round-trips instead of failing to decode.
        """
        mapping_file = tmp_path / "mapping_utf8.txt"
        mapping_file.write_bytes("É 2\nA 2\n".encode("utf-8"))
        monkeypatch.setattr(utils_module, "_MAPPING_FILE", mapping_file)
        assert read_string_to_number_mapping() == {"É": "2", "A": "2"}

    @staticmethod
    def test_mapping_file_read_once_per_process(tmp_path, monkeypatch):
        """
        #116 criterion 1: repeated string_to_number calls open the
        mapping file exactly once per process. A unique tmp copy
        guarantees a cold cache entry regardless of test order.
        """
        mapping_file = tmp_path / "char_number_correspodence.txt"
        mapping_file.write_bytes(
            utils_module._MAPPING_FILE.read_bytes())
        monkeypatch.setattr(utils_module, "_MAPPING_FILE", mapping_file)
        real_open = builtins.open
        opens = []

        def counting_open(file, *args, **kwargs):
            if str(file) == str(mapping_file):
                opens.append(str(file))
            return real_open(file, *args, **kwargs)

        monkeypatch.setattr(utils_module, "open", counting_open,
                            raising=False)
        results = [string_to_number("9878SCHOOL") for _ in range(5)]
        assert results == ["9878724665"] * 5
        assert len(opens) == 1

    @staticmethod
    def test_mutating_returned_mapping_does_not_corrupt_cache():
        """
        #116/#124: the mapping handed out by
        read_string_to_number_mapping is a copy; mutating it must
        not corrupt the cached mapping used by string_to_number.
        """
        mapping = read_string_to_number_mapping()
        mapping["A"] = "9"
        del mapping["B"]
        mapping["Q"] = "0"
        assert string_to_number("ABQ") == "227"
        assert read_string_to_number_mapping()["A"] == "2"
