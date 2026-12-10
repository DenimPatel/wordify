"""
Console-script entry point for Wordify (#130).

Usage:
    wordify NUMBER [--all] [--dictionary PATH]
    wordify --words WORDS

Number mode wordifies with the bundled dictionary (loaded from
package data, never a cwd-relative path) unless --dictionary points
at a custom txt wordlist. Words mode is the static letter-to-digit
conversion and needs no dictionary. Invalid input prints the
library's friendly message to stderr and exits 1 with empty stdout
(no traceback); usage errors exit 2 via argparse. A valid number
with no dictionary match prints nothing and exits 0.
"""
import argparse
import sys

from algorithm.wordifier import Wordifier


def build_parser():
    parser = argparse.ArgumentParser(
        prog="wordify",
        description="Wordify a phone number, or convert vanity words back to digits.",
    )
    parser.add_argument(
        "number", nargs="?", help="phone number to wordify (e.g. 9878724665)")
    parser.add_argument(
        "--words",
        metavar="WORDS",
        help="vanity word or number to convert to digits (e.g. 55PIZZA)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="print every wordification, one per line (number mode only)",
    )
    parser.add_argument(
        "--dictionary",
        metavar="PATH",
        help="custom txt dictionary path (default: bundled dictionary)",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if bool(args.number) == bool(args.words):
        parser.error("provide a NUMBER to wordify, or --words WORDS to convert back")
    if args.words and args.all:
        parser.error("--all applies only to number mode")
    try:
        if args.words:
            print(Wordifier.words_to_number(args.words))
            return 0
        wordifier = Wordifier()
        if args.dictionary:
            wordifier.add_words_to_dictionary(args.dictionary)
        else:
            wordifier.load_bundled_dictionary()
        if args.all:
            for result in wordifier.all_wordifications(args.number):
                print(result)
        else:
            result = wordifier.number_to_words(args.number)
            if result:
                print(result)
        return 0
    except (ValueError, TypeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
