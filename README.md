# ![codebooks](assets/readme-banner.png)

Discover the categories that fit your unstructured text.

[![Python 3.11+](assets/badges/python.svg)](pyproject.toml)
[![Agent skill](assets/badges/skill.svg)](skills/codebooks-cli/SKILL.md)
[![MIT license](assets/badges/license.svg)](LICENSE)

Most annotation tools assume you already know your categories. `codebooks` is for the part
before that: reading excavation reports, court rulings, patient notes or interviews, and
working out what to mark, which questions to ask, and how to decide the hard cases.

Your agent does the reading and the judging. `codebooks` is the plain-code CLI it works
with. It checks every file, keeps versions, and tells the agent what needs attention next.
It never calls a model.

What you end up with:

- **A codebook**: the things to mark, the links between them and the questions to answer,
  each with a definition, where its borders are, and real examples from your texts.
- **Annotated texts**, each tied to the codebook version it was annotated with.
- **A readable guide**, for the people or models that will annotate the rest.

## Why not just prompt for a taxonomy?

| Asking a model for categories | Developing a codebook with `codebooks` |
|---|---|
| Categories come from one pass over a sample | Categories are tested on new texts, round after round |
| A quote may be paraphrased or made up | Every quote must be found in the text, word for word |
| A forced choice hides what doesn't fit | `nothing_fits` and `unsure` are recorded, and point to what to fix |
| A blank looks the same as "none" | "None", "nothing fits", "unsure" and "not looked at" are four different things |
| Renaming a category breaks earlier results | Ids never change, entries are retired rather than deleted, and old annotations keep their meaning |
| You stop when it feels done | A stopping signal counts new texts that changed nothing |

## How it works

A codebook is a blank form. An annotation file is that form filled in for one text.

| | Codebook | Annotations of one text |
|---|---|---|
| **Things** | Mention types: "mark every burial mound" | Mentions: "a long barrow" is one |
| **Links** | Relation types: "mark where finds were made" | Relations: the axe was found in the barrow |
| **Questions** | Attributes: "what kind of fieldwork?" | Answers: excavation |

The agent tests the codebook on new texts. Each passage that doesn’t fit
is a chance to improve a definition or add a category.

![Read a few texts and draft the codebook. Check and save, annotate new texts, then run status. If something doesn’t fit, revise the codebook and repeat from check and save. When varied new texts need no changes and all rechecks are done, write the guide.](assets/workflow.png)

In the [excavation report example](skills/codebooks-cli/SKILL.md), `codebooks status`
shows two decisions to revisit. No mention type fits “its eastern end”, and
the pottery points to two possible periods.

![Terminal excerpt from codebooks status monuments showing one text left to annotate, one Nothing fits and one Unsure.](assets/terminal.png)

<details>
<summary>Read the full terminal output as text</summary>

```text
$ codebooks status monuments
Purpose: Compare prehistoric monuments across excavation reports.
Latest version: 1 (2026-12-26: First draft from one report)
Texts: 2, annotated: 1

Texts not annotated (1)
  - r13

Nothing fits, so something may be missing from the codebook (1)
  - r12: type of mention 3 "its eastern end"

Unsure, so a definition may be unclear (1)
  - r12: period for the text: The pottery may be Neolithic, but one sherd looks like Bronze Age work

Not used in any text (3)
  - category `survey` of `report_kind`
  - category `neolithic` of `period`
  - category `bronze_age` of `period`

Without `not_when` or examples (10)
  - attribute `report_kind`: no not_when or examples
  - category `excavation` of `report_kind`: no not_when or examples
  - category `survey` of `report_kind`: no not_when or examples
  - attribute `period`: no not_when or examples
  - category `neolithic` of `period`: no not_when or examples
  - category `bronze_age` of `period`: no not_when or examples
  - mention type `burial_mound`: no examples
  - attribute `length_m`: no not_when or examples
  - mention type `find`: no examples
  - relation type `found_in`: no not_when or examples

Stopping signal: 1 new text fully annotated since something was last added, retired or restored (version 1)
```

</details>

When the codebook changes, `status` also lists which earlier texts need rechecking, and
why.

## Get started

Install the CLI with [uv](https://docs.astral.sh/uv/):

```bash
uv tool install git+https://github.com/kasperjunge/codebooks
```

Then teach your agent to use it: copy [skills/codebooks-cli](skills/codebooks-cli) to
where your agent finds skills. For Claude Code that is `~/.claude/skills/`, or
`.claude/skills/` in a project.

Put your texts in a folder and ask, for example:

> Develop a codebook for the reports in `monuments/texts`. I want to compare prehistoric
> monuments across them.

The agent will ask you about the purpose first, because the purpose decides which
distinctions matter. It will come back to you with real borderline passages, not abstract
questions.

## Commands

```bash
codebooks init monuments --purpose "Compare monuments across excavation reports."
codebooks check monuments     # find mistakes, and how to fix them
codebooks save monuments --reason "First draft from five reports"
codebooks status monuments    # what to annotate, recheck or reconsider
codebooks guide monuments     # write a readable guide.md
codebooks view monuments      # read the codebook and the annotations in a browser
```

`view` serves a read-only page at http://127.0.0.1:8765/.

- **Read** one text at a time. Select a mention to see its answers and definition.
  Use **Texts** to search and filter, then move through the results or pick one at random.
- **Codebook** shows the entries and how often each is used. Select an entry to read
  passages in context, or compare two entries and open the texts behind them.
- **Review** collects what was left open, unused entries, texts to recheck and problems.
  It uses the same rules as `status` for unused entries and rechecks.

The file formats, with a complete example, are in [the skill](skills/codebooks-cli/SKILL.md).
The words we use are defined in [GLOSSARY.md](GLOSSARY.md).

## Rules it keeps

- **An id never changes.** A name and a definition can.
- **Saved entries are retired, not deleted,** so old annotations keep their meaning.
- **An annotation file names the codebook version it follows** and is checked against that
  version.
- **Texts never change.** `check` reports a text that differs from the last saved version.

## Not covered (yet)

- Joining two mentions of the same thing (coreference).
- Events with named roles, and mentions made of several separate pieces.
- Links between texts.
- Comparing several annotators. There is one annotation file per text.
- Anything other than text.

## Background

The approach borrows from qualitative content analysis, linguistic annotation and
information extraction. [wiki/terms-and-practices.md](wiki/terms-and-practices.md) records
what those fields call these things, and how they develop category systems, with sources.

## Development

```bash
uv sync
uv run pytest
uv run ruff check
```

The page behind `codebooks view` is a Svelte app in [viewer/](viewer/README.md). It is built
into `src/codebooks/viewer/app/`, which is committed so that installing needs no Node.

See the [brand guide](BRAND.md) for Tabby, the project colors and the GitHub social preview.

## License

[MIT](LICENSE)

<p align="center">
  <img src="assets/tabby/sleeping.png" width="120" alt="Tabby asleep on a stack of books">
</p>
