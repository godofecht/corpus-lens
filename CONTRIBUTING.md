# Contributing

Thanks for taking a look.

## Getting set up

```bash
git clone https://github.com/godofecht/corpus-lens.git
cd corpus-lens
pip install -e ".[dev]"
pytest
```

The whole suite runs offline. The core has no required dependencies, so the default suite needs nothing beyond pytest.

## What makes a good pull request

- **A test that fails before the change and passes after it.** For a bug, the
  test should encode the case that was wrong.
- **One concern per pull request.** Two unrelated fixes are easier to review as
  two pull requests.
- **Match the surrounding style.** Comments explain why, since the code already
  says what.

Run `ruff check .` before pushing. CI runs the suite on Python 3.9, 3.11 and 3.13,
so avoid syntax newer than 3.9.

## Reporting a bug

Include the input that triggered it, what you expected, and what happened. For
corpus-lens, a minimal reproducing input is worth more than a description of it.

## Scope

corpus-lens analyses a body of writing as a whole. Anything that needs a GPU, a
hosted service, or a heavyweight dependency in the core belongs behind an optional
extra rather than in the default install.

## Licence

Contributions are accepted under the MIT licence, the same terms as the project.
