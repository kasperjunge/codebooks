# codebooks

A CLI that an agent uses to develop a codebook from texts. Read README.md first, then
`skills/codebooks-cli/SKILL.md`, which has the file formats.

- Use the words in GLOSSARY.md, in code, docs and conversation. Avoid the words it lists
  under _Avoid_. When a new term is needed, propose it for the glossary.
- The CLI is plain code and never calls a model. Anything that needs judgement, such as
  asking the user for the purpose, is an instruction in the skill.
- `src/codebooks/codebook.py` and `annotations.py` hold the concepts. `project.py` holds
  the folder and versions, `status.py` what needs attention.
- Problems are collected, not raised one by one. Each says where it is and how to fix it.
- When a command or a file format changes, change the skill too. The skill's example runs
  as a test.
- Kasper decides the concepts. Propose a change to a concept and get a yes before
  adding it.
- Every rule has a test.
- Run `uv run pytest` and `uv run ruff check` before committing.
