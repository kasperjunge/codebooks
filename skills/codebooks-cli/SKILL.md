---
name: codebooks-cli
description: Develop a codebook from a set of texts with the `codebooks` command - learn which things, links and questions matter in a domain, define them, annotate texts with them, and revise until new texts bring nothing new. Use when asked to find a taxonomy, schema, categories or labels in unstructured text, to write annotation guidelines, or to annotate texts with a codebook, or when a folder has a codebook.yaml.
---

# Developing a codebook

A codebook says what to mark in a text and which questions to answer about it. Think of
it as a blank form. An annotation file is that form filled in for one text. You write the
codebook, fill it in for real texts, and use what does not fit to improve it.

You do the reading and the judging. The `codebooks` command checks your files, keeps
versions, and shows what needs attention. It never changes `codebook.yaml` or your
annotations.

If `codebooks` is not found, ask the user how to install it. In a clone of its
repository, `uv run codebooks` works.

In an interactive terminal, headings and counts use color. Set `NO_COLOR=1`
for plain output. Redirected output is already plain.

## Before you start

Agree on the **purpose** with the user. It decides which distinctions matter, so don't
guess it. If the request doesn't make these clear, ask:

- What will the annotated texts be used for? Which questions should they answer?
- What is out of scope?

Write the purpose as one to three sentences.

## Commands

Every command takes the codebook's folder as an argument. The default is the current one.

| Command | What it does |
|---|---|
| `codebooks init FOLDER --purpose "..."` | Creates the folder |
| `codebooks check FOLDER` | Lists mistakes and how to fix them |
| `codebooks status FOLDER` | Shows what needs attention. `--all` shows long lists in full |
| `codebooks save FOLDER --reason "..."` | Saves `codebook.yaml` as a new version |
| `codebooks guide FOLDER` | Writes the latest version as `guide.md`, for people to read |
| `codebooks view FOLDER` | Serves a local web page where people read the codebook and the annotations. `--port`, `--host`, `--no-check` |

`status`, `save` and `guide` stop if `check` finds mistakes in the codebook or the texts.
`status` also stops at mistakes in the annotations.

`view` is for the user, not for you: it runs until stopped and shows nothing you cannot
read in the files. Start it only when the user wants to look, in the background, and give
them the link. It only reads the folder, and reads the files again as they change.
Read opens one text at a time. Codebook compares entries using passages from the texts.
Review shows what was left open, unused entries, texts to recheck and problems. With
`--no-check`, unused entries and texts to recheck are unavailable.

```
FOLDER/
  codebook.yaml         the draft you edit
  texts/r12.txt         the texts, one .txt file each. Never edit them
  annotations/r12.yaml  you write one per text, with the same name as the text
  versions/             written by `codebooks save`. Never edit them
```

## The loop

1. **Read a varied handful of texts**, about five. Note what recurs and matters for the
   purpose.
2. **Draft `codebook.yaml`.** Start small. Leave out what you have not seen in a text.
3. **`check`, then `save`** with a reason. Annotations refer to a saved version, so save
   before you annotate.
4. **Annotate** those texts, then a few new ones. Run `check`.
5. **Run `status`** and decide what each finding means. See "What to change".
6. **Revise** `codebook.yaml`, `check`, and `save` with a reason that says what you saw,
   not only what you did.
7. **Recheck** the texts that `status` lists. Read each one again with the new version,
   correct the file, and set its `codebook_version` to the new number. Set it only when you have read the text.
8. **Repeat from step 4** with new texts.

### When to stop

Stop when all of these are true:

- A round of new texts led to nothing being added, merged or split. The last line of
  `status` counts the new texts since that last happened.
- Those texts were varied, not more of the same.
- No text needs rechecking, and every "nothing fits" and "unsure" has been considered.

If the texts run out first, write the guide anyway, say that the latest changes were not
tested on new texts, and ask for more.

The count is a signal, not proof. After version 1 it includes the texts you drafted from,
so subtract those. Tell the user how many texts it rests on. Then run
`guide`, and give the user a short summary with the choices they should review. Offer
`codebooks view` for reviewing the annotations themselves.

## Writing the codebook

There are three kinds of things to define:

- **Mention types**: things to mark in the text, such as a person or a burial mound.
- **Relation types**: links between two mentions, such as "found in".
- **Attributes**: questions about the whole text, a mention or a relation.

Choose like this:

- What something *is* becomes a mention type. What a text is *about* becomes an attribute
  of the text.
- Each mention has exactly one type. If a distinction cuts across types, make it an
  attribute.
- Use a parent when a type is a kind of another type. It then has its parent's attributes
  too. The same goes for categories: choosing one also means its parent.
- Use subtypes when the kinds need different questions or links. Use an attribute with
  categories when they only need a label, or when one mention can be several kinds.

This text is `texts/r12.txt` in the examples below:

```text
The excavation at Nørremark uncovered a long barrow at the northern field edge.
The barrow was 42 m long. A flint axe lay in its eastern end. The pottery may be
Neolithic, but one sherd looks like Bronze Age work.
```

A complete `codebook.yaml`:

```yaml
purpose: Compare prehistoric monuments across excavation reports.

mention_types:
  - id: burial_mound
    name: Burial mound            # optional; can be changed later, the id cannot
    definition: A constructed mound that covers one or more graves.
    use_when: The text identifies one specific mound.
    not_when: The mound is natural, or the text is about mounds in general.
    attributes:
      - id: length_m
        definition: The length of the mound in metres.
        answer: number            # categories, number or text
        min: 0                    # how many answers it needs
        max: 1                    # and how many it can have, or `unlimited`
  - id: long_barrow
    parent: burial_mound
    definition: A burial mound that is long rather than round.
    not_when: The text does not give the shape. Use burial_mound.
    examples:
      - text: r12
        quote: 'a long barrow at the northern field edge'
  - id: find
    definition: An object that was found during the fieldwork.
    not_when: It is part of a building or a grave. That is not an object.

relation_types:
  - id: found_in
    definition: The find was made inside the monument.
    from: [find]                  # their subtypes are allowed too
    to: [burial_mound]
    directed: true                # false if the two ends can be swapped

attributes:                       # questions about the whole text
  - id: report_kind
    definition: What kind of fieldwork the text describes.
    answer: categories
    min: 1
    max: 1
    categories:
      - id: excavation
        definition: The ground was opened.
      - id: survey
        definition: The site was recorded without digging.
  - id: period
    definition: The period the site is dated to.
    answer: categories
    min: 1
    max: unlimited
    categories:
      - id: neolithic
        definition: Dated to the Neolithic.
      - id: bronze_age
        definition: Dated to the Bronze Age.
```

Good entries:

- **`definition`** says what it is. For a subtype: the parent, plus what sets it apart
  from its siblings.
- **`not_when`** names the neighbour to use instead. Most mistakes happen at the borders.
- **`examples`** are quotes copied from the texts. Choose a typical one and a hard one.
- **`id`** is short, in lower case, and describes the thing. It can never be changed.
  Types and attributes share one set of ids. If two types need the same question, put it
  on a common parent.

`use_when`, `not_when` and `examples` work on every kind of entry. Add them where an
annotator could go wrong. The list of entries without them in `status` does not have to
become empty.

## Annotating

`annotations/r12.yaml`:

```yaml
codebook_version: 1
by: claude
mentions:
  - id: 1
    type: long_barrow
    quote: 'a long barrow at the northern field edge'
    answers:
      length_m: 42
  - id: 2
    type: find
    quote: 'A flint axe'
  - id: 3
    type: nothing_fits
    quote: 'its eastern end'
relations:
  - type: found_in
    from: 2
    to: 1
answers:
  report_kind: excavation
  period: {unsure: 'The pottery may be Neolithic, but one sherd looks like Bronze Age work'}
```

- **Copy quotes exactly.** Line breaks don't matter, but everything else does. If a quote
  occurs more than once, add `occurrence: 2` for the second, or use a longer quote.
  Matches inside longer words count too, so a longer quote is safer.
- **Put quotes and reasons in single quotes,** and double any single quote inside:
  `'the farmer''s field'`. Otherwise YAML drops everything after ` #` without a warning,
  and a comma or a colon can break the file.
- Mark each place where a thing is mentioned as its own mention. The number of mentions
  is not the number of different things.
- Write each link once, between the mentions nearest to where the text states it.
- If it matters whether something like a pronoun counts as a mention, decide it in the
  type's definition.
- Several answers are a list: `period: [neolithic, bronze_age]`.
- `by` is who annotated.

**Be honest about what you did.** These are the signals you learn from:

| Write | When |
|---|---|
| `nothing_fits` | You looked, and the codebook has nothing for it. Something may be missing |
| `{unsure: "why"}` | You looked and could not decide. A definition may be unclear |
| `[]` | The answer is none, and the codebook allows that (`min: 0`). Also for `mentions: []` and `relations: []` |
| Leave it out | You have not looked. `status` lists it as work left to do |

Never force a text into the nearest category. Use `nothing_fits` or `unsure` as an answer
or as the `type` of a mention or relation. Mark something as `nothing_fits` only if it
matters for the purpose.

## What to change

Find the cause before you edit. A mistake of your own is no reason to change the codebook.

| You see | Consider |
|---|---|
| Several `nothing_fits` with something in common | Add a type, category or attribute |
| One `nothing_fits` | Wait for more texts, unless the purpose clearly needs it |
| `unsure` between two entries | Say in both `not_when` where the border is |
| The same `unsure` again after that | Merge them, if the purpose does not need the difference |
| One entry holds clearly different things | Split it |
| An entry is not used in any text | Retire it, or look for texts where it should occur |
| `unsure` because the text itself is unclear | Nothing. That is a fact about the text |

Don't remove a distinction only because it is hard. Ask whether the purpose needs it.

**Before the first save** you can change anything. After that, entries in a saved version
can't be deleted. Retire them, so old annotations still make sense:

```yaml
  - id: long_barrow
    definition: A burial mound that is long rather than round.
    parent: burial_mound
    retired:
      reason: The reports rarely say whether a mound is long or round.
      replaced_by: [burial_mound]     # optional
```

- **Merge:** retire one, and widen the definition of the other.
- **Split:** add the new ones, and retire the old with both in `replaced_by`.
- For both, search the other entries for the old id before you save, above all in
  `not_when`, and point them to the replacement.
- **Let a relation connect more:** add to its `from` or `to`. `status` lists every text
  where someone has looked for relations.
- **Rename:** change `name`. Keep the `id`.
- **Narrow or widen:** edit the definition. `status` lists the texts that use the entry.
  If you *widened* it, also look again at texts that don't use it: they may have cases
  that count now, and `status` can't know that.

## Things that need the user

Ask before you change the purpose, and before you retire something the user asked for.
Bring them real borderline passages, not abstract questions.
