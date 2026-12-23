# codebooks

A command-line tool for developing a codebook: a description of what to mark in a set of
texts, which questions to answer about them, and how to decide.

It is made for an AI agent that reads unstructured text in a complex domain and works out
how to structure it. The agent does the reading and judging. The tool checks its files,
keeps versions, and shows what needs attention. It never calls a model.

## How it works

A codebook is a blank form. An annotation file is that form filled in for one text. The
agent drafts the codebook, fills it in for real texts, and uses what doesn't fit to
improve it.

| | Codebook | Annotations of one text |
|---|---|---|
| **Things** | Mention types: "mark every burial mound" | Mentions: "a long barrow" is one |
| **Links** | Relation types: "mark where finds were made" | Relations: the axe was found in the barrow |
| **Questions** | Attributes: "what kind of fieldwork?" | Answers: excavation |

Every choice can also be answered with `nothing_fits` (something may be missing from the
codebook) or `unsure` (a definition may be unclear). A question left out means that nobody
has looked.

## Install

```bash
uv tool install .      # in a clone of this repository
```

To teach an agent to use it, copy [skills/codebooks-cli](skills/codebooks-cli) to where
your agent finds skills. For Claude Code that is `~/.claude/skills/`, or `.claude/skills/`
in a project.

## Commands

```bash
codebooks init monuments --purpose "Compare monuments across excavation reports."
codebooks check monuments     # find mistakes, and how to fix them
codebooks save monuments --reason "First draft from five reports"
codebooks status monuments    # what to annotate, recheck or reconsider
codebooks guide monuments     # write a readable guide.md
```

The file formats, with a complete example, are in
[the skill](skills/codebooks-cli/SKILL.md).

## Rules worth knowing

- **An id never changes.** A name and a definition can.
- **Saved entries are retired, not deleted,** so old annotations keep their meaning.
- **An annotation file names the codebook version it follows** and is checked against that
  version. `status` works out which texts a later change affects.
- **Texts never change.** `check` reports a text that differs from the last saved version.

## Not covered

- Two mentions of the same thing are not joined together (coreference).
- Events with named roles, and mentions made of several separate pieces.
- Links between texts.
- Comparing several annotators. There is one annotation file per text.
- Anything other than text.

## Background

[wiki/terms-and-practices.md](wiki/terms-and-practices.md) records what other fields call
these things, and how they develop category systems.

## Development

```bash
uv sync
uv run pytest
uv run ruff check
```
