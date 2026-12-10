
"""
utility function to perform string manipulation/conversion/modification
"""
from __future__ import annotations

import re
from functools import cache
from importlib.resources import files as _resource_files
from pathlib import Path


def bundled_data_path(filename: str) -> Path:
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

# Single module-level digit->characters constant (#116), mirroring
# NUMBER_TO_CHARACTERS in assets/js/wordifier.js. Tuple values keep
# the shared constant itself immutable; lookups return list copies
# so callers can never corrupt it by mutating a result (#124).
_NUMBER_TO_CHARACTERS = {
    "2": ("A", "B", "C"),
    "3": ("D", "E", "F"),
    "4": ("G", "H", "I"),
    "5": ("J", "K", "L"),
    "6": ("M", "N", "O"),
    "7": ("P", "Q", "R", "S"),
    "8": ("T", "U", "V"),
    "9": ("W", "X", "Y", "Z"),
}

def ensure_str_type(value: str, name: str) -> str:
    """
    Raise TypeError naming the expected str type unless value is str.
    Callers invoke this first, before any re/file work (issue #71).
    """
    if not isinstance(value, str):
        raise TypeError(f"{name} must be str, got {type(value).__name__}.")
    return value

@cache
def _load_string_to_number_mapping(mapping_path: str) -> dict[str, str]:
    """
    Read and parse the character->number mapping file, cached per
    path (#116): the shipped mapping is a constant, so the file is
    read at most once per process (per _MAPPING_FILE value, which
    tests may point at a fixture file). The cached dict is internal
    only; public entry points never hand it out mutably (#124).
    """
    mapping = {}
    with open(mapping_path, encoding='utf-8') as file:
        for line in file:
            parts = line.split()
            if not parts:
                continue
            (key, val) = parts
            mapping[str(key)] = str(val)
    return mapping

def read_string_to_number_mapping() -> dict[str, str]:
    """
    return map which maps characters to numbers (a copy of the
    cached mapping, so callers cannot corrupt it: #124/#116)
    """
    return dict(_load_string_to_number_mapping(str(_MAPPING_FILE)))

def remove_non_alpha_numeric(input_string: str) -> str:
    """
    return string by removing non alpha numric characters from it

    Policy (#139, both ports): re \\W strips punctuation/whitespace
    including non-ASCII (en-dash, NBSP, fullwidth hyphen, ZWSP),
    while unicode letters/digits and '_' are kept here and rejected
    later by the digits-only validation (#113).
    """
    ensure_str_type(input_string, "input_string")
    return re.sub(r'\W+', '', input_string)

def string_to_number(text: str) -> str:
    """
    return string by replacing characters with corresponding number
    """
    ensure_str_type(text, "text")
    mapping = _load_string_to_number_mapping(str(_MAPPING_FILE))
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

def find_number_to_character_mapping(number: str) -> list[str] | None:
    """
    Return correspondence from number to characters
    ex: "4" -> ["G", "H", "I"]
    Input should be valid query i.e. input can't be 0 or 1
    TO DO: Should shift to txt file??
    """
    try:
        # Return a copy (#124): callers must not corrupt the shared
        # module-level keypad constant by mutating the result.
        return list(_NUMBER_TO_CHARACTERS[number])
    except KeyError:
        return None
