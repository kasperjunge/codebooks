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

**Early development.** The CLI and file formats may change. Keep a backup of your
codebook folder before upgrading.

## Try it with two reports

![The viewer shows a selected long barrow, its length and definition, and an uncertain period](assets/viewer.png)

With [uv](https://docs.astral.sh/uv/) installed, try the example without an agent.

```bash
git clone https://github.com/kasperjunge/codebooks.git
cd codebooks
uv run codebooks status examples/monuments
uv run codebooks view examples/monuments
```

Open the printed link and select the long barrow. The [walkthrough](examples/monuments/)
shows where its length comes from and why the period was left open. Try the second
report yourself or give the included prompt to your agent. Press Ctrl+C to stop the viewer.

## Where do codebooks come from?

In qualitative content analysis, researchers use a codebook to define categories and
show when each applies. That helps them make consistent decisions across texts and
compare, for example, the reasons people give in interviews for leaving a job.

`codebooks` also draws on linguistic annotation and information extraction. By marking
mentions and the relations between them, you can compare which objects were found in
which kinds of monuments across excavation reports.

See [Terms and practices](wiki/terms-and-practices.md) for more on these fields and their
methods.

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

Read a few varied texts, draft the codebook and save a version. Annotate new texts,
then run `status`. Revise, save and recheck as needed. Each save updates the guide.

In the [excavation report example](skills/codebooks-cli/references/annotations.md),
`codebooks status` shows two decisions to revisit. No mention type fits “its eastern
end”, and the pottery points to two possible periods.

```text
$ codebooks status examples/monuments
Purpose: Compare prehistoric monuments across excavation reports.
Latest version: 1 (2026-12-27: First draft from one report)
Texts: 2, annotated: 1

To do
  Texts not annotated (1)
    - r13

Left open
  Nothing fits (1)
    - r12: type of mention 3 "its eastern end"
  Unsure (1)
    - r12: period for the text: The pottery may be Neolithic, but one sherd looks like Bronze Age work

Codebook (use --all for details)
  Not used in any text (3)
  Without `not_when` or examples (10)

Stopping signal: 1 new text fully annotated since something was last added, retired or restored (version 1)
```

Use `status --all` for full lists, including which entries are unused or lack
`not_when` or examples. When the codebook changes, `status` also lists which earlier texts need rechecking, and
why.

## Get started

Install the CLI with [uv](https://docs.astral.sh/uv/):

```bash
uv tool install git+https://github.com/kasperjunge/codebooks
```

Then teach your agent to use it: copy [skills/codebooks-cli](skills/codebooks-cli) to
where your agent finds skills. For Claude Code that is `~/.claude/skills/`, or
`.claude/skills/` in a project.

**Before sharing sensitive texts**, check where your agent sends data and what it
retains. The CLI works locally. Your agent may send texts to an external service.
The codebook, guide and annotation files can contain exact quotes.

Put your texts in a folder and ask, for example:

> Develop a codebook for the reports in `monuments/texts`. I want to compare prehistoric
> monuments across them.

The agent will ask you about the purpose first, because the purpose decides which
distinctions matter. It will come back to you with real borderline passages, not abstract
questions.

## Commands

```bash
codebooks init monuments --purpose "Compare monuments across excavation reports."
codebooks save monuments --reason "First draft from five reports"
codebooks status monuments    # check files and see what needs attention
codebooks view monuments      # read the codebook and the annotations in a browser
```

`save` writes a new version and replaces `guide.md`. Edit `codebook.yaml` to change the guide.
Problems in annotation files appear in `status` and do not block a save.

`view` serves a read-only page at http://127.0.0.1:8765/.

- **Read** one text at a time. Select a mention to see its answers and definition.
  Use **Texts** to search and filter, then move through the results or pick one at random.
- **Codebook** shows the entries and how often each is used. Select an entry to read
  passages in context, or compare two entries and open the texts behind them.
- **Review** collects what was left open, unused entries, texts to recheck and problems.
  It uses the same rules as `status` for unused entries and rechecks.

See the complete [codebook](skills/codebooks-cli/references/codebook.md) and
[annotation file](skills/codebooks-cli/references/annotations.md) in the skill.
The words we use are defined in [GLOSSARY.md](GLOSSARY.md).

## Rules it keeps

- **An id never changes.** A name and a definition can.
- **Saved entries are retired, not deleted,** so old annotations keep their meaning.
- **An annotation file names the codebook version it follows** and is checked against that
  version.
- **Texts never change.** `status` reports a text that differs from the last saved version.

## Not covered (yet)

- Joining two mentions of the same thing (coreference).
- Events with named roles, and mentions made of several separate pieces.
- Links between texts.
- Comparing several annotators. There is one annotation file per text.
- Anything other than text.

## Development

```bash
uv sync
uv run pytest
uv run ruff check
```

The page behind `codebooks view` is a Svelte app in [viewer/](viewer/README.md). It is built
into `src/codebooks/viewer/app/`, which is committed so that installing needs no Node.

See the [brand guide](BRAND.md) for Tabby, the project colors and the GitHub social preview.

## Contributions

We aren't accepting outside contributions or pull requests at the moment.
See [our contribution policy](CONTRIBUTING.md).

## License

[MIT](LICENSE). The viewer includes [third-party software and notices](src/codebooks/viewer/app/THIRD-PARTY.md).

<p align="center">
  <img src="assets/tabby/sleeping.png" width="120" alt="Tabby asleep on a stack of books">
</p>
