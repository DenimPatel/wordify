"""
test module for basic utility functions
"""
import inspect
from pathlib import Path

import pytest

import utils.utils as utils_module
from algorithm.wordifier import Wordifier
from utils.utils import remove_non_alpha_numeric, \
    string_to_number, \
    find_number_to_character_mapping

class TestRemoveNonAlphaNumeric:
    """
        test for fucntion remove_non_alpha_numeric
    """

    @staticmethod
    def test_function1():
        """
        test function: basic
        """
        test_string = "aihadjfn-kjadfj-jafkj-"
        assert remove_non_alpha_numeric(test_string) == "aihadjfnkjadfjjafkj"

    @staticmethod
    def test_function2():
        """
        test function: adverse
        """
        test_string = "--@&*$&@*)-aih[[[[[ad.......jf====^&(*)=n-kja------dfj-jafkj-------"
        assert remove_non_alpha_numeric(test_string) == "aihadjfnkjadfjjafkj"

    @staticmethod
    def test_function3():
        """
        test fuction: corner case
        """
        test_string = "--803(345)1645"
        assert remove_non_alpha_numeric(test_string) == "8033451645"

    @staticmethod
    def test_function4_non_ascii_stripped_and_kept_classes():
        """
        #139: Python \\W strips non-ASCII punctuation/whitespace
        (en-dash, em-dash+NBSP, fullwidth hyphen, ZWSP) but keeps
        unicode letters/digits and '_' (rejected later by the
        digits-only validation, #113).
        """
        for formatted in (
            "987\u2013872\u20134665",
            "(987)\u2014\u00a0872\u20144665",
            "987\uff0d872\uff0d4665",
            "987\u200b872\u200b4665",
        ):
            assert remove_non_alpha_numeric(formatted) == "9878724665"
        assert remove_non_alpha_numeric("café") == "café"
        assert remove_non_alpha_numeric("９８７") == "９８７"
        assert remove_non_alpha_numeric("²³4567") == "²³4567"
        assert remove_non_alpha_numeric("987_872") == "987_872"

class TestStringToNumber:
    """
    test function string_to_number
    """
    @staticmethod
    def test_string_to_number_1():
        """
        test case:
        """
        return_val = string_to_number("CDzZ")
        assert return_val == "2399"

    @staticmethod
    def test_string_to_number_2():
        """
        test case:
        """
        return_val = string_to_number("AAazZZ")
        assert return_val == "222999"

    @staticmethod
    def test_string_to_number_3():
        """
        test case:
        """
        return_val = string_to_number("ZZ5AA")
        assert return_val == "99522"

    @staticmethod
    def test_string_to_number_4():
        """
        test case:
        """
        return_val = string_to_number("PQRS")
        assert return_val == "7777"

    @staticmethod
    def test_string_to_number_5():
        """
        test case:
        """
        return_val = string_to_number("9XYZ")
        assert return_val == "9999"

    @staticmethod
    def test_string_to_number_non_ascii_letters_raise_value_error():
        """
        Direct helper rejects non-ASCII letters with ValueError
        naming the character (#69), never raw KeyError from the
        A-Z-only mapping.
        """
        for bad, char in (("café", "é"), ("É", "É"), ("naïve", "ï")):
            with pytest.raises(ValueError, match="Unsupported") as exc:
                string_to_number(bad)
            assert char in str(exc.value)

class TestNonStringInputs:
    """
    Non-str inputs raise TypeError naming str (#71 criterion 1),
    before any re/file work in the utility helpers.
    """

    @staticmethod
    def test_non_string_inputs_raise_type_error():
        for bad in (None, 123, [9], b"HELLO"):
            with pytest.raises(TypeError, match="must be str"):
                string_to_number(bad)
            with pytest.raises(TypeError, match="must be str"):
                remove_non_alpha_numeric(bad)


class TestNumberToCharacterMapping:
    """
    Test correspondence from number to characters
    """
    @staticmethod
    def test_num_to_chars_mapping():
        """
        Test mapping from Number to list of chars
        """
        assert find_number_to_character_mapping("2") == ["A", "B", "C"]
        assert find_number_to_character_mapping("3") == ["D", "E", "F"]
        assert find_number_to_character_mapping("4") == ["G", "H", "I"]
        assert find_number_to_character_mapping("5") == ["J", "K", "L"]
        assert find_number_to_character_mapping("6") == ["M", "N", "O"]
        assert find_number_to_character_mapping("7") == ["P", "Q", "R", "S"]
        assert find_number_to_character_mapping("8") == ["T", "U", "V"]
        assert find_number_to_character_mapping("9") == ["W", "X", "Y", "Z"]

    @staticmethod
    def test_num_to_chars_mapping2():
        """
        Test mapping from Number to list of chars for adverserial cases
        """
        assert find_number_to_character_mapping("1") is None
        assert find_number_to_character_mapping("0") is None
        assert find_number_to_character_mapping("Z") is None
        assert find_number_to_character_mapping("@") is None

    @staticmethod
    def test_mutating_returned_mapping_does_not_corrupt_later_lookups():
        """
        #124 criterion 2: mutating a returned list (append/pop/del)
        must not affect subsequent lookups or combinations, under the
        current fresh-dict implementation or a module-constant one.
        """
        returned = find_number_to_character_mapping("2")
        returned.append("Z")
        returned.pop()
        returned.append("Z")
        del returned[0:1]
        assert find_number_to_character_mapping("2") == ["A", "B", "C"]
        assert Wordifier.find_all_combinations("22") == [
            "AA", "AB", "AC",
            "BA", "BB", "BC",
            "CA", "CB", "CC",
        ]

    @staticmethod
    def test_digit_map_is_single_module_level_constant():
        """
        #116 criterion 2 (source-test pattern): the digit->characters
        map is one module-level constant, not rebuilt per call.
        """
        constant = utils_module._NUMBER_TO_CHARACTERS
        assert {k: list(v) for k, v in constant.items()} == {
            "2": ["A", "B", "C"], "3": ["D", "E", "F"],
            "4": ["G", "H", "I"], "5": ["J", "K", "L"],
            "6": ["M", "N", "O"], "7": ["P", "Q", "R", "S"],
            "8": ["T", "U", "V"], "9": ["W", "X", "Y", "Z"],
        }
        source = Path(utils_module.__file__).read_text(encoding="utf-8")
        assert "_NUMBER_TO_CHARACTERS = {" in source
        func_source = inspect.getsource(find_number_to_character_mapping)
        assert 'mapping["2"]' not in func_source

    @staticmethod
    def test_out_of_range_digits_return_none():
        """
        #116 criterion 2: digits/letters outside 2-9 return None.
        """
        assert find_number_to_character_mapping("0") is None
        assert find_number_to_character_mapping("1") is None
        assert find_number_to_character_mapping("x") is None
