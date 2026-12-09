
"""
utility function to perform string manipulation/conversion/modification
"""
import re
from importlib.resources import files as _resource_files
from pathlib import Path

def bundled_data_path(filename):
    """
    Return the path of a data file shipped with the installed
    package (#112): the ``data`` package via importlib.resources
    when present, else the sibling ``data/`` directory next to
    this package (checkout layout, identical relative position).
    Works from any cwd in both layouts.
    """
    try:
        packaged = _resource_files("data") / filename
    except (ImportError, AttributeError, TypeError, ValueError):
        packaged = None
    if packaged is not None and packaged.is_file():
        return Path(str(packaged))
    return Path(__file__).resolve().parent.parent / "data" / filename

_MAPPING_FILE = bundled_data_path("char_number_correspodence.txt")

def ensure_str_type(value, name):
    """
    Raise TypeError naming the expected str type unless value is str.
    Callers invoke this first, before any re/file work (issue #71).
    """
    if not isinstance(value, str):
        raise TypeError(f"{name} must be str, got {type(value).__name__}.")
    return value

def read_string_to_number_mapping():
    """
    return map which maps characters to numbers
    """
    mapping = {}
    with open(_MAPPING_FILE, encoding='utf-8') as file:
        for line in file:
            parts = line.split()
            if not parts:
                continue
            (key, val) = parts
            mapping[str(key)] = str(val)
    return mapping

def remove_non_alpha_numeric(input_string):
    """
    return string by removing non alpha numric characters from it
    """
    ensure_str_type(input_string, "input_string")
    return re.sub(r'\W+', '', input_string)

def string_to_number(text):
    """
    return string by replacing characters with corresponding number
    """
    ensure_str_type(text, "text")
    mapping = read_string_to_number_mapping()
    ans = ""
    for char in text:
        if char.isalpha() and not char.isascii():
            # #69: 'é'.isalpha() is True but the mapping is A-Z only;
            # reject clearly instead of leaking KeyError 'É'.
            # Mirrored in JS stringToNumber (WordifierError).
            raise ValueError(
                f"Unsupported character {char!r}: only ASCII letters "
                "(A-Z, a-z) are supported."
            )
        if char.isalpha():
            ans += mapping[char.upper()]
        else:
            ans += char
    return ans

def find_number_to_character_mapping(number):
    """
    Return correspondence from number to characters
    ex: "4" -> ["G", "H", "I"]
    Input should be valid query i.e. input can't be 0 or 1
    TO DO: Should shift to txt file??
    """
    mapping = {}
    mapping["2"] = ["A", "B", "C"]
    mapping["3"] = ["D", "E", "F"]
    mapping["4"] = ["G", "H", "I"]
    mapping["5"] = ["J", "K", "L"]
    mapping["6"] = ["M", "N", "O"]
    mapping["7"] = ["P", "Q", "R", "S"]
    mapping["8"] = ["T", "U", "V"]
    mapping["9"] = ["W", "X", "Y", "Z"]
    try:
        # Return a copy (#124): callers must not corrupt shared/future
        # module-level keypad constants by mutating the result.
        return list(mapping[number])
    except KeyError:
        return None
