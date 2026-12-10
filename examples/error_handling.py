"""
Error-handling example (#186): invalid inputs raise friendly
ValueError/TypeError (never tracebacks in library code), while a
valid number with no match simply returns ''.

Run from the repository root: ``python examples/error_handling.py``
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from algorithm.wordifier import Wordifier


def main():
    wordifier = Wordifier.with_bundled_dictionary()
    cases = [
        ("0/1 after prefix", lambda: wordifier.number_to_words("5550100")),
        ("too long", lambda: wordifier.number_to_words("98787246651234")),
        ("non-digit letters", lambda: wordifier.number_to_words("55PIZZA")),
        ("empty words input", lambda: Wordifier.words_to_number("")),
        ("non-string input", lambda: wordifier.number_to_words(5574992)),
        (
            "missing dictionary file",
            lambda: wordifier.add_words_to_dictionary("no-such-words.txt"),
        ),
    ]
    for label, call in cases:
        try:
            print(label, "->", call())
        except (ValueError, TypeError, FileNotFoundError) as exc:
            print(label, "->", type(exc).__name__ + ":", exc)

    # No match is a result, not an error.
    print("no match 2222222 ->", repr(wordifier.number_to_words("2222222")))
    # An unloaded Wordifier also returns '' (see with_bundled_dictionary).
    print("unloaded ->", repr(Wordifier().number_to_words("9878724665")))


if __name__ == "__main__":
    main()
