"""
Test Dictionary DS
"""
from pathlib import Path

import pytest

from algorithm.dictionary import Dictionary

DICTIONARY_TXT = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "google_10000_medium.txt"
)

class TestDictionary:
    """
    Test Dictionary DS implementation
    """
    @staticmethod
    def test_dictionary_constuction():
        """
        Test whether dictionary construction works properly
        """
        dictionary_obj = Dictionary()
        assert dictionary_obj is not None
        assert len(dictionary_obj) == 0

    @staticmethod
    def test_dictionary_after_one_addition():
        """
        Test dictionary status after adding one word
        """
        dictionary_obj = Dictionary()
        add_word = "az"
        dictionary_obj.add_single_word(add_word)
        assert dictionary_obj.search(add_word) is True
        assert len(dictionary_obj) == 1
        assert dictionary_obj.search_multi_words(add_word * 3) is True

    @staticmethod
    def test_dictionary_after_multi_addition():
        """
        Test dictionary status after adding one word
        """
        dictionary_obj = Dictionary()
        add_word1 = "az"
        add_word2 = "by"
        add_word3 = "cx"
        dictionary_obj.add_single_word(add_word1)
        dictionary_obj.add_single_word(add_word2)
        dictionary_obj.add_single_word(add_word3)
        assert dictionary_obj.search(add_word1) is True
        assert dictionary_obj.search(add_word2) is True
        assert dictionary_obj.search(add_word3) is True
        assert dictionary_obj.search("random") is False
        assert len(dictionary_obj) == 3
        assert dictionary_obj.search_multi_words(add_word1 + add_word3) is True

    @staticmethod
    def test_dictionary_text_read():
        """
        Test dictionary adds words from text file properly
        """
        dictionary_obj = Dictionary()
        dictionary_obj.add_to_dictionary_from_txt(str(DICTIONARY_TXT))
        assert len(dictionary_obj) == 5459

    @staticmethod
    def test_dictionary_text_read_skips_blank_lines(tmp_path):
        """
        Blank/whitespace-only lines (incl. trailing blank line) are
        skipped, not IndexError (issue #72 criterion 1).
        """
        wordlist = tmp_path / "words.txt"
        wordlist.write_bytes(b"  hello\n\n   \n\t\nworld\n\n")
        dictionary_obj = Dictionary()
        dictionary_obj.add_to_dictionary_from_txt(str(wordlist))
        assert len(dictionary_obj) == 2
        assert dictionary_obj.search("hello") is True
        assert dictionary_obj.search("world") is True

    @staticmethod
    def test_dictionary_text_read_crlf_matches_lf(tmp_path):
        """
        CRLF files load identically to LF files (#72 criterion 1).
        """
        lf_file = tmp_path / "words_lf.txt"
        crlf_file = tmp_path / "words_crlf.txt"
        lf_file.write_bytes(b"hello\nworld\n")
        crlf_file.write_bytes(b"hello\r\nworld\r\n\r\n   \r\n")
        lf_dictionary = Dictionary()
        lf_dictionary.add_to_dictionary_from_txt(str(lf_file))
        crlf_dictionary = Dictionary()
        crlf_dictionary.add_to_dictionary_from_txt(str(crlf_file))
        assert len(crlf_dictionary) == len(lf_dictionary) == 2
        assert crlf_dictionary.search("hello") is True
        assert crlf_dictionary.search("world") is True

    @staticmethod
    def test_dictionary_text_read_utf8_word(tmp_path):
        """
        File is decoded as utf-8 (#72 criterion 2): a non-ASCII word
        reaches Trie validation (ValueError naming 'é', per #9)
        instead of failing to decode.
        """
        wordlist = tmp_path / "words_utf8.txt"
        wordlist.write_bytes("café\n".encode("utf-8"))
        dictionary_obj = Dictionary()
        with pytest.raises(ValueError, match="é"):
            dictionary_obj.add_to_dictionary_from_txt(str(wordlist))
        assert len(dictionary_obj) == 0

    @staticmethod
    def test_dictionary_missing_file_message_includes_path(tmp_path):
        """
        Missing file raises FileNotFoundError naming the path as
        given (#72 criterion 3).
        """
        missing = tmp_path / "absent_words_72.txt"
        dictionary_obj = Dictionary()
        with pytest.raises(FileNotFoundError) as excinfo:
            dictionary_obj.add_to_dictionary_from_txt(str(missing))
        assert str(missing) in str(excinfo.value)

    @staticmethod
    def test_dictionary_text_read_multi_token_first_only(tmp_path):
        """
        Documented loader policy (#72 criterion 3, preserving prior
        behaviour): only the first whitespace token of a line is
        inserted; the rest of the line is ignored.
        """
        wordlist = tmp_path / "words_multi.txt"
        wordlist.write_bytes(b"hello world\nfoo bar baz\n")
        dictionary_obj = Dictionary()
        dictionary_obj.add_to_dictionary_from_txt(str(wordlist))
        assert len(dictionary_obj) == 2
        assert dictionary_obj.search("hello") is True
        assert dictionary_obj.search("foo") is True
        assert dictionary_obj.search("world") is False
        assert dictionary_obj.search("bar") is False

    @staticmethod
    def test_dictionary_text_read_uppercase_raises_value_error(tmp_path):
        """
        Documented #9 case policy (#72 criterion 3): tokens are
        inserted verbatim into the Trie, which only supports
        'a'-'z', so an uppercase line raises ValueError (never
        IndexError) and inserts nothing.
        """
        wordlist = tmp_path / "words_upper.txt"
        wordlist.write_bytes(b"HELLO\n")
        dictionary_obj = Dictionary()
        with pytest.raises(ValueError, match="Trie only supports"):
            dictionary_obj.add_to_dictionary_from_txt(str(wordlist))
        assert len(dictionary_obj) == 0
# TO DO: Add more test cases
 