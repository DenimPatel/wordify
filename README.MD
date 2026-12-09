

# Wordify Phone Number
#### Wordify is a Python package to wordify Phone numbers.

**Live demo:** [denimpatel.github.io/wordify](https://denimpatel.github.io/wordify/)

Main 3 functionalities are:

- number_to_words()
    
      takes a string representing phone number and returns wordified string.

- words_to_numbers()
   
      takes wordified string and returns phone number.

- all_wordifications()
  
      takes a string representing phone number and returns a list of all wordified numbers.

## Local setup and runbook

Run the setup commands below from the repository root (they use
paths relative to it, and the demo server serves the current
directory). Once set up, pytest and `run_code.py` work from any
working directory when invoked by path — for example with absolute
paths from `/tmp` — because they resolve repo files from their own
location, not the cwd. The usage snippet below is the exception: its
relative `data/...` dictionary path is resolved against the cwd.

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

Note: the snippet's `data/...` path below is relative to the current
working directory, so run it from the repository root or replace it
with an absolute path (as `run_code.py` does with `Path(__file__)`).

```python
from  algorithm.wordifier import Wordifier

wordifier = Wordifier()
wordifier.add_words_to_dictionary("data/google_10000_medium.txt")
number = "9878724665"
wordified_number = "9878SCHOOL"
response = wordifier.words_to_number(wordified_number) # returns phone number 
response = wordifier.number_to_words(number) # returns wordified number
response = wordifier.all_wordifications(number) # returns list of woridifed number
```
#### Output:
```python
Words to number: Query:  9878SCHOOL Response:  9878724665 

Number to words: Query:  9878724665 Response:  9878SCHOOL 

All wordification for Number:  9878724665
['98STRAIN65', '987TRAIN65', '9878SCHOOL'] 
```
## Assumptions:
- The cleaned number contains 3 to 13 characters (typical phone numbers are 9 to 12 digits). Inputs longer than 13 characters (`MAX_NUMBER_LENGTH` in `algorithm/wordifier.py`) raise `ValueError` immediately instead of hanging, since combination generation grows exponentially.
- The number can't have 0 and 1 digit except for the initial two positions
- Initial two numbers are not used for wordification
- Dictionary may contain duplicate words

## Contributing
Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

Please make sure to update tests as appropriate.

## License
[MIT](https://choosealicense.com/licenses/mit/)
