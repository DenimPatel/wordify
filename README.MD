

# Wordify Phone Number
#### Wordify is a Python package to wordify Phone numbers.

**Live demo:** [denimpatel.github.io/wordify](https://denimpatel.github.io/wordify/)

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

Note: the snippet loads the dictionary bundled as package data
(`load_bundled_dictionary()`, resolving `data/google_10000_medium.txt`
via the installed package), so it works from any working directory
both in a checkout and after `pip install .`; no checkout path is
needed. Passing the relative `data/google_10000_medium.txt` path to
`add_words_to_dictionary()` likewise falls back to the bundled copy
when no such file exists relative to the cwd.

```python
from  algorithm.wordifier import Wordifier

wordifier = Wordifier()
wordifier.load_bundled_dictionary()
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
## Assumptions:
- For `number_to_words` / `all_wordifications`, after punctuation is removed, the cleaned number must be 3 to 13 digits long (`MAX_NUMBER_LENGTH = 13` in `algorithm/wordifier.py` is the enforced maximum). Inputs cleaning to fewer than 3 or more than 13 characters, or containing non-digit characters, raise `ValueError` immediately instead of hanging, since combination generation grows exponentially.
- The first two digits are kept as an area/prefix code and never wordified; the remaining digits can't include 0 or 1 (such inputs raise `ValueError`).
- Dictionary deduplicates words: `len(Dictionary)` counts each unique word once, so duplicate `add_single_word` calls or duplicate loader lines do not increase the count. The bundled dictionary has no duplicates and loads as 5459 unique words; duplicate words never produce duplicate wordification results.

## Contributing
Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

Please make sure to update tests as appropriate.

Contributors and AI coding agents: read [`AGENTS.md`](AGENTS.md) first — it documents the architecture (Python library + JS demo port), the hard invariants (Python/JS parity, dictionary sync, cwd-independent packaged data, the 95% coverage gate, demo output escaping), the exact setup/test/deploy commands, and the known traps. `improve.md` holds the autonomous improvement loop's process prompt and defers to `AGENTS.md` on code facts.

## License
[MIT](https://choosealicense.com/licenses/mit/)
