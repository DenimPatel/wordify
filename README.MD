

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

Run every command below from the repository root: the code loads
`data/...` files by relative path, so pytest and `run_code.py` only
work from there.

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
- `.venv/bin/pytest` from the repo root should pass (expect 40 passed
  or more as tests are added; 60 passed when this runbook was verified).
- The coverage command above is the gate: it measures only `algorithm/`
  and `utils/` with branch coverage (configured in `.coveragerc`,
  `fail_under = 95`) and exits non-zero below 95%. Measured baseline is
  99.61% (81 passed on 2026-12-09; the only partial branch is
  `algorithm/dictionary.py:38->37`), so the gate sits below baseline
  with headroom. `test/` and `run_code.py` are excluded. CI runs this
  same command.
- `.venv/bin/python run_code.py` prints `9878SCHOOL`, `9878724665`, and
  `['98STRAIN65', '987TRAIN65', '9878SCHOOL']`.
- To try the demo, open <http://127.0.0.1:8001/> and stop the server
  with Ctrl-C when done.

Opening `index.html` via `file://` does not work: the demo fetches
`data/words.json`, which browsers block on `file://` pages. Serve it
over http as above, or use the live demo linked at the top of this file.

## Usage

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
