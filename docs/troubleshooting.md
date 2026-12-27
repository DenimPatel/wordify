# Troubleshooting

Common problems when using wordify, and what to check first.

## No words are returned

- Digits 0 and 1 have no letters on a phone keypad, so numbers containing them have fewer options. Try the remaining digits on their own to see what is possible.
- Very short numbers may not match any word in the bundled word lists.
- Check the number has no spaces, brackets, or country code mixed into the part you want to wordify.

## The CLI will not start

- Confirm Python 3.9 or newer is installed and active in your shell.
- Reinstall with `pip install wordify`, or `pip install -e .` from a clone.
- Run `wordify --help` to confirm the entry point is on your path.

## The web demo shows stale results

- Hard refresh the page so the service worker picks up the latest files.
- Try a private window to rule out a cached copy.

## Results look wrong for a word

Check the word against the keypad mapping in the README. If a mapping still looks wrong, open an issue with the number, the word returned, and the word you expected.
