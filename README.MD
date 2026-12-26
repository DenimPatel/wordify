

# Wordify Phone Number
#### Wordify is a Python package to wordify Phone numbers.

**Live demo:** [denimpatel.github.io/wordify](https://denimpatel.github.io/wordify/)

## Why Wordify?

Wordify is for people who already have a number and want to know what memorable words it can spell. It works both ways: turn a number into words, turn words back into a number, or list every wordification for a number. It is a Python package you can run yourself, with a live demo, rather than a service that sells or assigns you a new vanity number.

|  | Wordify | Vanity-number services |
| --- | --- | --- |
| Starting point | A number you already have | Choosing or buying a new number |
| Result | Words hidden in that number | A number built around a chosen word |
| Use | Python package and live demo | A paid service or number provider |

Main 3 functionalities are:

- Wordifier().number_to_words(number)

      takes a string representing phone number and returns wordified string.

- Wordifier.words_to_number(query_string)

      takes wordified string and returns phone number.

- Wordifier().all_wordifications(number)

      takes a string representing phone number and returns a list of all wordified numbers.

## Local setup and runbook

Run the setup commands below from the repository root (they use
paths relative to it, and the demo server serves the current
directory). Once set up, pytest, `run_code.py`, and the usage
snippet work from any working directory — for example with absolute
paths from `/tmp` — because they resolve repo/packaged data files
from their own location, not the cwd.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest
.venv/bin/pytest -q --cov=algorithm --cov=utils --cov-branch --cov-fail-under=95
.venv/bin/python run_code.py
python3 -m http.server --bind 127.0.0.1 8001
```

- `pip install -r requirements.txt` installs the pinned test
  dependencies (pytest and pytest-cov, which pulls in coverage); the
  library itself uses only the standard library.
- `.venv/bin/pytest` should pass with no failures (the exact test
  count grows as tests are added; run it to see the current total).
- The coverage command above is the gate: it measures only `algorithm/`
  and `utils/` with branch coverage (configured in `.coveragerc`,
  `fail_under = 95`) and exits non-zero below 95%. Run it to see the
  current coverage — no measured percentage is recorded here, since
  it changes as code and tests evolve. `test/` and `run_code.py` are
  excluded (not in the coverage source). CI runs this same command.
- `.venv/bin/python run_code.py` prints `9878SCHOOL`, `9878724665`, and
  `['98STRAIN65', '987TRAIN65', '9878SCHOOL']`.
- To try the demo, open <http://127.0.0.1:8001/> and stop the server
  with Ctrl-C when done.

Opening `index.html` via `file://` does not work: the demo fetches
`data/words.json`, which browsers block on `file://` pages. Serve it
over http as above, or use the live demo linked at the top of this file.

## Usage

60-second quickstart:

1. Set up the checkout as in *Local setup and runbook* above
   (`python3 -m venv .venv`, then `.venv/bin/pip install -r requirements.txt`),
   or `pip install .` from a clone for package-only use.
2. Run the snippet below (or `.venv/bin/python run_code.py`).
3. Serve the demo with `python3 -m http.server --bind 127.0.0.1 8001`
   and open <http://127.0.0.1:8001/>.

Note: the snippet uses the one-call `Wordifier.with_bundled_dictionary()`
factory (#176), which loads the dictionary bundled as package data
(resolving `data/google_10000_medium.txt` via the installed package), so it
works from any working directory both in a checkout and after
`pip install .`; no checkout path is needed. (The explicit
`Wordifier()` + `load_bundled_dictionary()` sequence remains available for
building custom dictionaries incrementally.) Passing the relative
`data/google_10000_medium.txt` path to `add_words_to_dictionary()` likewise
falls back to the bundled copy when no such file exists relative to the cwd.
To debug an empty result, inspect `len(wordifier)` / `wordifier.word_count`
(unique loaded words), `wordifier.is_dictionary_loaded`, `'word' in wordifier`
membership, `repr(wordifier)`, and `Wordifier.__version__` (#190).

```python
from  algorithm.wordifier import Wordifier

wordifier = Wordifier.with_bundled_dictionary()
number = "9878724665"
wordified_number = "9878SCHOOL"
response = Wordifier.words_to_number(wordified_number) # returns phone number
print("Words to number: Query: ", wordified_number, "Response: ", response, "\n")
response = wordifier.number_to_words(number) # returns wordified number
print("Number to words: Query: ", number, "Response: ", response, "\n")
response = wordifier.all_wordifications(number) # returns list of wordified numbers
print("All wordification for Number: ", number)
print(response, "\n")
```
#### Output:
```
Words to number: Query:  9878SCHOOL Response:  9878724665 

Number to words: Query:  9878724665 Response:  9878SCHOOL 

All wordification for Number:  9878724665
['98STRAIN65', '987TRAIN65', '9878SCHOOL'] 
```

From the shell (after `pip install .`), the `wordify` console script
runs the same conversions without writing a Python file:

```bash
wordify 9878724665          # 9878SCHOOL
wordify 9878724665 --all    # every wordification, one per line
wordify --words 55PIZZA     # 5574992
wordify 9878724665 --dictionary mywords.txt   # custom txt dictionary
printf '9878724665\n5574992\n' | wordify --stdin          # batch, one result per line
printf '55PIZZA\n' | wordify --stdin --words              # batch words mode
wordify 9878724665 --json   # {"input": "9878724665", "result": "9878SCHOOL"}
```

Exit codes: `0` success (a valid number with no match prints nothing
and exits 0; in `--stdin` text mode it prints an empty line so output
lines stay aligned), `1` runtime error (friendly `error: ...` on
stderr, no traceback; in batch mode remaining lines still process),
`2` usage error. With `--stdin --json`, output is a JSON array with
one `{"input", "result"}` (or `"results"` with `--all`) object per
non-blank line, or `{"input", "error"}` for a failed line.

### Input behaviour at a glance

| Input | `number_to_words` / `all_wordifications` | `words_to_number` |
|---|---|---|
| `(987) 872-4665` | Punctuation/whitespace cleaned first, then treated as `9878724665` | Letters become keypad digits; digits, spaces and `()-.` pass through (`18-SUPPORT` → `18-7877678`) |
| Cleaned length | Must be 3–13 digits; shorter/longer raises `ValueError` | Unbounded (linear scan, no length cap) |
| Letters in a number input | Raises `ValueError` (digits only) | — |
| `0`/`1` after the first two digits | Raises `ValueError` (`555-0100` is rejected) | Typed `0`/`1` digits pass through unchanged |
| First two digits | Always kept as prefix, never wordified | Converted like any other character |
| Valid but no dictionary match | Returns `''` / `[]` (not an error) | n/a |
| Multiple matches | `number_to_words` keeps the longest word (later candidate wins a tie); `all_wordifications` lists every match in generation order | n/a |
| Empty string | Raises `ValueError` | Raises `ValueError` |
| Non-ASCII letter (`café`) | Cleaned to digits-only check first, then rejected | Raises `ValueError` naming the character |
| Non-string input | Raises `TypeError` | Raises `TypeError` |

Custom dictionary files (`add_words_to_dictionary`): one word per
line, only the first token of each line is used, words must be
lowercase `a`–`z`, and loading is atomic — an invalid token raises
`ValueError` and leaves the dictionary unchanged. The bundled
dictionary loads 5459 unique words.

Native inputs (#181): paths may be `os.PathLike`; word lists from
notebooks/generated sets can load without a temp file via
`wordifier.add_words_from_iterable(words, normalize_case=False)`
(returns new unique words added; blanks skipped, atomic).
`normalize_case=True` lowercases entries before validation (default
strict `a`–`z`). `wordifier.clear_dictionary()` empties the
dictionary; `replace_dictionary_from_txt(path)` /
`replace_dictionary_from_iterable(words)` swap atomically (a failed
load leaves the current dictionary untouched).

Batch use (#187): reuse one loaded instance for a whole list with
`wordifier.wordify_many(numbers)` (order-preserving; invalid items
raise by default, or yield `None` with `collect_errors=True`).
Generation cost is exponential in cleaned length: typical 10-digit
numbers are fast, but pathological 13-digit inputs (e.g. all `9`s)
can take tens of seconds to exhaust — set job timeouts accordingly.
After loading, conversions only read the dictionary, so concurrent
calls on one instance are safe in CPython provided the dictionary
is not mutated (add/remove/replace/clear) from another thread
meanwhile.

Opt-in ranking and explanation (#180/#183):
`wordifier.ranked_wordifications(number, limit=None, min_word_length=1)`
deduplicates `all_wordifications()`, filters by matched-word length,
stable-sorts longest-first (generation order breaks ties), and truncates
to `limit`. `wordifier.explain_wordification(number)` returns `None` when
no wordification exists, otherwise a dict (`input`, `cleaned`, `prefix`,
`word`, `segments`, `suffix`, `matched_length`, `result`) describing the
`number_to_words` winner. Both apply the same
`TypeError`/`ValueError` validation as the core calls (ranking also
validates `limit`/`min_word_length`).

Examples (run from the repository root, no install needed):

- `python examples/basic.py` — the three core operations
  (`run_code.py` is a backwards-compatible shim for this file).
- `python examples/custom_dictionary.py` — your own word list via
  txt file or iterable.
- `python examples/batch_csv.py` — wordify a CSV column with
  `wordify_many`.
- `python examples/error_handling.py` — friendly errors vs. empty
  results.

## Assumptions:
- For `number_to_words` / `all_wordifications`, after punctuation is removed, the cleaned number must be 3 to 13 digits long (`MAX_NUMBER_LENGTH = 13` in `algorithm/wordifier.py` is the enforced maximum). Inputs cleaning to fewer than 3 or more than 13 characters, or containing non-digit characters, raise `ValueError` immediately instead of hanging, since combination generation grows exponentially.
- The first two digits are kept as an area/prefix code and never wordified; the remaining digits can't include 0 or 1 (such inputs raise `ValueError`).
- Dictionary deduplicates words: `len(Dictionary)` counts each unique word once, so duplicate `add_single_word` calls or duplicate loader lines do not increase the count. The bundled dictionary has no duplicates and loads as 5459 unique words; duplicate words never produce duplicate wordification results.
- Wordify only converts numbers and words; it does not reserve, register, or check availability of phone numbers, trademarks, domains, or handles. Check availability and rights with your carrier/provider and qualified advisors before use — the demo checklist is general information, not legal advice.

## Contributing
Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

Please make sure to update tests as appropriate.

Contributors and AI coding agents: read [`AGENTS.md`](AGENTS.md) first — it documents the architecture (Python library + JS demo port), the hard invariants (Python/JS parity, dictionary sync, cwd-independent packaged data, the 95% coverage gate, demo output escaping), the exact setup/test/deploy commands, and the known traps. `improve.md` holds the autonomous improvement loop's process prompt and defers to `AGENTS.md` on code facts.

## License
[MIT](https://choosealicense.com/licenses/mit/)
