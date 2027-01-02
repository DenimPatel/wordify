# Contributing to Wordify

Thanks for helping out! For anything bigger than a small fix, please open an issue first so we can agree on the approach.

## Setup

```sh
git clone https://github.com/<your-username>/wordify.git
cd wordify
python3 -m pip install pytest
```

The package itself only uses the Python standard library. `pytest` is needed for the tests.

## Running the tests

From the repository root:

```sh
pytest -q
```

All tests live in `test/`. Add or update tests for any change to `algorithm/` or `utils/`.

To try the browser demo locally, serve the repository root with `python3 -m http.server`, then open http://localhost:8000. The page loads `data/words.json`, so opening `index.html` directly from disk will not work.

## Python / JavaScript parity

The live demo runs a JavaScript port of the Python code:

| Python | JavaScript |
|---|---|
| `algorithm/wordifier.py`, `algorithm/dictionary.py`, `utils/utils.py` | `assets/js/wordifier.js` |
| `algorithm/trie.py` | `assets/js/trie.js` |

If you change behavior on one side, make the same change on the other in the same pull request, so the demo and the package give the same results. Check a few numbers from the README in both: run `pytest -q` for Python, and use the demo page for JavaScript.

## Dictionary rules

- `data/google_10000_medium.txt` holds one word per line. Only the first whitespace-separated token on each line is used, and lines with fewer than two characters (including blank lines) are skipped.
- `data/words.json` is the same word list, in the same order, for the browser demo. When you edit the `.txt` file, regenerate the JSON:

  ```sh
  python3 -c "import json; words=[l.split()[0] for l in open('data/google_10000_medium.txt') if len(l) > 1]; json.dump(words, open('data/words.json', 'w'))"
  ```

- Words map to keypad digits 2–9, as listed in `data/char_number_correspodence.txt`.

## Pull request checklist

- [ ] `pytest -q` passes
- [ ] Tests added or updated for behavior changes
- [ ] Python and JavaScript changed together, if behavior changed
- [ ] `data/words.json` regenerated, if `data/google_10000_medium.txt` changed
- [ ] README updated, if usage or assumptions changed
- [ ] The PR description links the issue (for example, "Closes #12")
