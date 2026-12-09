"""
Test Dictionary DS
"""
from pathlib import Path

import pytest

from algorithm.dictionary import Dictionary
from algorithm.wordifier import Wordifier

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

    @staticmethod
    def test_add_single_word_empty_raises_no_mutation():
        """
        add_single_word('') raises ValueError, no state change (#120
        criterion 1): len unchanged and search('') remains False.
        """
        dictionary_obj = Dictionary()
        with pytest.raises(ValueError):
            dictionary_obj.add_single_word("")
        assert len(dictionary_obj) == 0
        assert dictionary_obj.search("") is False
        # Also with pre-existing state.
        dictionary_obj.add_single_word("pizza")
        with pytest.raises(ValueError):
            dictionary_obj.add_single_word("")
        assert len(dictionary_obj) == 1
        assert dictionary_obj.search("") is False
        assert dictionary_obj.search("pizza") is True

    @staticmethod
    def test_add_single_word_non_string_raises_type_error_naming_str():
        """
        Non-string words raise TypeError naming str, no mutation
        (#120 criterion 1); ['pizza'] must not silently insert.
        """
        for bad in (None, 123, ["pizza"]):
            dictionary_obj = Dictionary()
            with pytest.raises(TypeError, match="str"):
                dictionary_obj.add_single_word(bad)
            assert len(dictionary_obj) == 0
            assert dictionary_obj.search("") is False
            assert dictionary_obj.search("pizza") is False

    @staticmethod
    def test_dictionary_text_read_atomic_midfile_invalid(tmp_path):
        """
        A file whose mid-file line is invalid (uppercase) raises
        ValueError naming the offending token and leaves the
        dictionary unchanged (#120 criterion 2): valid lines before
        it are not inserted, pre-existing words stay.
        """
        wordlist = tmp_path / "words_atomic.txt"
        wordlist.write_bytes(b"hello\nHELLOworld\nworld\n")
        dictionary_obj = Dictionary()
        dictionary_obj.add_single_word("school")
        with pytest.raises(ValueError, match="HELLOworld"):
            dictionary_obj.add_to_dictionary_from_txt(str(wordlist))
        assert len(dictionary_obj) == 1
        assert dictionary_obj.search("hello") is False
        assert dictionary_obj.search("world") is False
        assert dictionary_obj.search("HELLOworld".lower()) is False
        assert dictionary_obj.search("school") is True
        assert dictionary_obj.search("") is False
        # Dictionary is not corrupted: a later valid load still works.
        dictionary_obj.add_single_word("hello")
        assert len(dictionary_obj) == 2
        assert dictionary_obj.search("hello") is True

    @staticmethod
    def test_dictionary_text_read_atomic_digit_and_non_ascii(tmp_path):
        """
        Digit-containing and non-ASCII tokens anywhere in the file
        also abort the whole load atomically (#120 criterion 2),
        naming the offending token.
        """
        cases = [
            (b"hello\nabc1\nworld\n", "abc1"),
            ("hello\ncafé\nworld\n".encode("utf-8"), "café"),
        ]
        for index, (content, token) in enumerate(cases):
            wordlist = tmp_path / f"words_atomic_{index}.txt"
            wordlist.write_bytes(content)
            dictionary_obj = Dictionary()
            dictionary_obj.add_single_word("school")
            with pytest.raises(ValueError, match=token):
                dictionary_obj.add_to_dictionary_from_txt(str(wordlist))
            assert len(dictionary_obj) == 1
            assert dictionary_obj.search("hello") is False
            assert dictionary_obj.search("world") is False
            assert dictionary_obj.search("school") is True

    @staticmethod
    def test_add_single_word_duplicate_counts_once():
        """
        Duplicate add_single_word calls count once (#126 criterion 1):
        inserting 'hello' three times gives len 1, and a later new
        word still increments.
        """
        dictionary_obj = Dictionary()
        for _ in range(3):
            dictionary_obj.add_single_word("hello")
        assert len(dictionary_obj) == 1
        assert dictionary_obj.total_count == 1
        assert dictionary_obj.search("hello") is True
        dictionary_obj.add_single_word("world")
        dictionary_obj.add_single_word("hello")
        assert len(dictionary_obj) == 2
        assert dictionary_obj.search("world") is True

    @staticmethod
    def test_dictionary_text_read_duplicate_lines_count_once(tmp_path):
        """
        Duplicate loader lines count each word once (#126 criteria
        1-2) and yield the same searchable set as the deduplicated
        file.
        """
        dup_file = tmp_path / "words_dup.txt"
        dup_file.write_bytes(b"hello\nhello\nworld\nhello\nworld\n")
        dedup_file = tmp_path / "words_dedup.txt"
        dedup_file.write_bytes(b"hello\nworld\n")
        dup_dictionary = Dictionary()
        dup_dictionary.add_to_dictionary_from_txt(str(dup_file))
        dedup_dictionary = Dictionary()
        dedup_dictionary.add_to_dictionary_from_txt(str(dedup_file))
        assert len(dup_dictionary) == 2
        assert dup_dictionary.total_count == 2
        for word in ("hello", "world", "hell", "worlds", "pizza", ""):
            is_hello_or_world = word in ("hello", "world")
            assert dup_dictionary.search(word) is is_hello_or_world
            assert dup_dictionary.search(word) == dedup_dictionary.search(word)
        assert dup_dictionary.search_multi_words("helloworld") is True
        assert dedup_dictionary.search_multi_words("helloworld") is True

    @staticmethod
    def test_dictionary_text_read_duplicate_of_existing_counts_once(tmp_path):
        """
        Loader lines duplicating a pre-existing word (single-insert
        or earlier loader lines) do not inflate len (#126 criterion 1).
        """
        wordlist = tmp_path / "words_overlap.txt"
        wordlist.write_bytes(b"hello\nworld\nhello\n")
        dictionary_obj = Dictionary()
        dictionary_obj.add_single_word("hello")
        dictionary_obj.add_to_dictionary_from_txt(str(wordlist))
        assert len(dictionary_obj) == 2
        assert dictionary_obj.search("hello") is True
        assert dictionary_obj.search("world") is True

    @staticmethod
    def test_dictionary_text_read_duplicate_plus_invalid_is_atomic(tmp_path):
        """
        Deduplication happens during the validated (#120) load: a
        file with duplicate valid lines and an invalid token still
        raises ValueError naming the token and inserts nothing
        (#126 criterion 2, preserving #120 atomicity).
        """
        wordlist = tmp_path / "words_dup_atomic.txt"
        wordlist.write_bytes(b"hello\nhello\nHELLOworld\nworld\nworld\n")
        dictionary_obj = Dictionary()
        dictionary_obj.add_single_word("school")
        dictionary_obj.add_single_word("school")
        with pytest.raises(ValueError, match="HELLOworld"):
            dictionary_obj.add_to_dictionary_from_txt(str(wordlist))
        assert len(dictionary_obj) == 1
        assert dictionary_obj.search("hello") is False
        assert dictionary_obj.search("world") is False
        assert dictionary_obj.search("school") is True
        # Not corrupted: the valid duplicates-only load then works.
        wordlist.write_bytes(b"hello\nhello\nworld\n")
        dictionary_obj.add_to_dictionary_from_txt(str(wordlist))
        assert len(dictionary_obj) == 3
        assert dictionary_obj.search("hello") is True
        assert dictionary_obj.search("world") is True

    @staticmethod
    def test_duplicate_words_do_not_duplicate_wordifications():
        """
        Regression guard (#126 criterion 3, #20 other half):
        inserting 'school' twice yields no duplicate results.
        """
        wordifier = Wordifier()
        for word in ("school", "school", "train", "strain"):
            wordifier.add_single_word_to_dictionary(word)
        assert len(wordifier.dictionary) == 3
        assert wordifier.all_wordifications("9878724665") == [
            "98STRAIN65",
            "987TRAIN65",
            "9878SCHOOL",
        ]
# TO DO: Add more test cases
 