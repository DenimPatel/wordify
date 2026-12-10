"""
Console-script entry point for Wordify (#130, batch/JSON by #179).

Usage:
    wordify NUMBER [--all] [--dictionary PATH] [--json]
    wordify --words WORDS [--json]
    wordify --stdin [--words] [--all] [--dictionary PATH] [--json]

Number mode wordifies with the bundled dictionary (loaded from
package data, never a cwd-relative path) unless --dictionary points
at a custom txt wordlist. Words mode is the static letter-to-digit
conversion and needs no dictionary.

Exit codes: 0 on success (a valid number with no dictionary match
prints nothing in single text mode and exits 0; in batch text mode
it prints an empty line so output lines stay aligned with inputs);
1 on runtime errors (invalid input / unreadable dictionary: friendly
``error: ...`` on stderr, no traceback — in batch mode remaining
lines still process and the final exit is 1 if any line failed);
2 on usage errors (argparse).

--stdin reads one value per line (blank lines skipped), preserving
order. --json emits ``{"input", "result"}`` (or ``"results"`` with
--all) for single runs and a JSON array of those objects for batch
runs; per-line batch errors become ``{"input", "error"}`` entries.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from algorithm.wordifier import Wordifier


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wordify",
        description="Wordify a phone number, or convert vanity words back to digits.",
    )
    parser.add_argument(
        "number", nargs="?", help="phone number to wordify (e.g. 9878724665)")
    parser.add_argument(
        "--words",
        metavar="WORDS",
        nargs="?",
        const=True,
        help="convert WORDS to digits; with --stdin, read values from stdin instead",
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
    parser.add_argument(
        "--stdin",
        action="store_true",
        help="read one number (or --words value) per line from stdin",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit JSON instead of plain text",
    )
    return parser


def _load_wordifier(dictionary: str | None) -> Wordifier:
    wordifier = Wordifier()
    if dictionary:
        wordifier.add_words_to_dictionary(dictionary)
    else:
        wordifier.load_bundled_dictionary()
    return wordifier


def _number_entry(wordifier: Wordifier, value: str, want_all: bool) -> dict[str, Any]:
    if want_all:
        return {"input": value, "results": wordifier.all_wordifications(value)}
    return {"input": value, "result": wordifier.number_to_words(value)}


def _run_batch(args: argparse.Namespace, wordifier: Wordifier | None) -> int:
    values = []
    for raw in sys.stdin:
        value = raw.strip()
        if value:
            values.append(value)
    if wordifier is None and not args.words:
        wordifier = _load_wordifier(args.dictionary)
    entries = []
    any_error = False
    for value in values:
        try:
            if args.words:
                result = Wordifier.words_to_number(value)
                entries.append({"input": value, "result": result})
                if not args.json:
                    print(result)
            else:
                assert wordifier is not None  # loaded above for number mode
                entry = _number_entry(wordifier, value, args.all)
                entries.append(entry)
                if not args.json:
                    if args.all:
                        for result in entry["results"]:
                            print(result)
                    else:
                        print(entry["result"])
        except (ValueError, TypeError) as exc:
            any_error = True
            entries.append({"input": value, "error": str(exc)})
            print(f"error: {value!r}: {exc}", file=sys.stderr)
    if args.json:
        print(json.dumps(entries, indent=2))
    return 1 if any_error else 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    words_mode = args.words is not None
    if args.stdin and args.number:
        parser.error("--stdin reads lines from stdin; do not also give NUMBER")
    if words_mode and args.words is True and not args.stdin:
        parser.error("--words needs a value unless --stdin is given")
    if not args.stdin and bool(args.number) == words_mode:
        parser.error("provide a NUMBER to wordify, or --words WORDS to convert back")
    if words_mode and args.all:
        parser.error("--all applies only to number mode")
    try:
        if args.stdin:
            wordifier = None if args.words else _load_wordifier(args.dictionary)
            return _run_batch(args, wordifier)
        if args.words:
            result = Wordifier.words_to_number(args.words)
            if args.json:
                print(json.dumps({"input": args.words, "result": result}, indent=2))
            else:
                print(result)
            return 0
        wordifier = _load_wordifier(args.dictionary)
        if args.json:
            print(json.dumps(_number_entry(wordifier, args.number, args.all), indent=2))
        elif args.all:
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
