# text-classification

A definition of text classification, written as code. Read README.md first.

- `src/text_classification/definition.py` holds the concepts. It is the source of truth.
- `src/text_classification/verify.py` checks how schemas and annotations fit together.
- A rule about one object belongs in its constructor. A rule about how objects fit
  together belongs in a verifier.
- Kasper decides the concepts. Propose a change to a concept and get a yes before
  adding it.
- Every rule has a test. The README example runs as a test too.
- Run `uv run pytest` and `uv run ruff check` before committing.
