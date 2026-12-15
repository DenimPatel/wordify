# Maintaining the README translations

- [English source](./)
- [Simplified Chinese](README.zh.md)
- [Spanish](README.es.md)

Update the English README first. Compare the changed sections against each translation and carry over any new or removed sections, table rows, limits, caveats, and examples. Keep command and output blocks, filenames, API names, numbers, URLs, and link destinations unchanged. Translate link labels and prose. Update the language links together so readers can navigate among all versions.

Preview the Markdown and verify relative links (including the case-sensitive `README.MD`). Compare command and Python blocks byte for byte with the English source; displayed output may differ only in trailing whitespace. Recheck the documented sample with `python run_code.py` and run `node test-js/parity.mjs` when examples or behavior change.

The demo interface and bundled dictionary remain English. README translations do not imply that the converter accepts non-ASCII letters or generates words in the translation language. Disclose translation assistance in the pull request and distinguish language review from technical validation.
