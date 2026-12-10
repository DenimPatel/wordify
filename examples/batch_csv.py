"""
Batch CSV example (#186): wordify every number in a CSV file with
one loaded Wordifier (``wordify_many``, #187).

Run from the repository root: ``python examples/batch_csv.py``
"""
import csv
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from algorithm.wordifier import Wordifier


def main():
    rows = [
        {"customer": "Ada", "number": "9878724665"},
        {"customer": "Ben", "number": "5574992"},
        {"customer": "Cid", "number": "2222222"},
    ]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "numbers.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["customer", "number"])
            writer.writeheader()
            writer.writerows(rows)

        with path.open(newline="", encoding="utf-8") as handle:
            numbers = [row["number"] for row in csv.DictReader(handle)]

    # One loaded instance for the whole batch (#187).
    wordifier = Wordifier.with_bundled_dictionary()
    for number, best in zip(numbers, wordifier.wordify_many(numbers)):
        print(f"{number} -> {best or '(no match)'}")


if __name__ == "__main__":
    main()
