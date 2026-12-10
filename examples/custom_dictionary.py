"""
Custom dictionary example (#186): wordify with your own small word
list instead of the bundled dictionary.

Run from the repository root: ``python examples/custom_dictionary.py``
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from algorithm.wordifier import Wordifier


def main():
    # A brand-focused word list in a temp txt file (one word per line).
    brand_words = ["school", "pizza", "train"]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "mywords.txt"
        path.write_text("\n".join(brand_words) + "\n", encoding="utf-8")
        wordifier = Wordifier()
        # PathLike paths are accepted (#181).
        wordifier.add_words_to_dictionary(path)
        for number in ["9878724665", "5574992"]:
            print(number, "->", wordifier.number_to_words(number))

    # The same effect without any file: load words from an iterable,
    # with optional case normalization (#181).
    other = Wordifier()
    other.add_words_from_iterable(["School"], normalize_case=True)
    print("9878724665 ->", other.number_to_words("9878724665"))


if __name__ == "__main__":
    main()
