"""
Basic Wordify example: the three core operations on the canonical
vanity number ``9878SCHOOL`` <-> ``9878724665``.

Run from the repository root: ``python examples/basic.py``
(or ``python run_code.py``, the backwards-compatible shim).
"""
import sys
from pathlib import Path

# Allow running straight from a checkout without installing:
# put the repository root (parent of examples/) on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from algorithm.wordifier import Wordifier


def main():
    """
    Demonstrate the three Wordifier operations:

    1. Words to number
    2. Number to words
    3. All wordifications
    """
    # One-call factory (#176): bundled dictionary loaded, cwd-independent.
    wordifier = Wordifier.with_bundled_dictionary()

    # Functionality 1: Words to Number
    query_string = "9878SCHOOL"
    number = wordifier.words_to_number(query_string)
    print("\nWords to number: Query: ", query_string, "Response: ", number, "\n")

    # Functionality 2: Number to Words
    response = wordifier.number_to_words(number)
    print("Number to words: Query: ", number, "Response: ", response, "\n")

    # Functionality 3: All wordifications
    response = wordifier.all_wordifications(number)
    print("All wodification for Number: ", number)
    print(response, "\n")


if __name__ == "__main__":
    main()
