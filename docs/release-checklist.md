# Release checklist

Use this checklist before publishing a Wordify release.

## Before tagging

- [ ] Confirm the version in `pyproject.toml` matches the intended release.
- [ ] Run the Python tests in `test` and fix any failures.
- [ ] Run the JavaScript tests in `test-js` for changed demo code.
- [ ] Check `wordify_number` and `number_to_words` with the examples in `README.MD`.
- [ ] Confirm word list changes in `data` are included in the package data.
- [ ] Build the package and install it in a clean environment.

## After publishing

- [ ] Confirm the package installs from the published release.
- [ ] Open the live demo and wordify a sample number.
- [ ] Publish release notes covering API, data and demo changes.
