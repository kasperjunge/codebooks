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

In a clone, `examples/monuments/README.md` walks through the report in the references
and gives you a second report to annotate in a practice copy. Use the user's
purpose and texts to decide which entries belong in their own codebook.

## Before you start

Agree on the **purpose** with the user. It decides which distinctions matter, so don't
guess it. If the request doesn't make these clear, ask:

- What will the annotated texts be used for? Which questions should they answer?
- What is out of scope?

Write the purpose as one to three sentences.

## The loop

1. Read a varied handful of texts, about five. Note what recurs and matters for the purpose.
2. Run `codebooks init FOLDER --purpose "..."`. Put one text per `texts/ID.txt`. Never
   edit the texts. For an existing folder, start with `codebooks status FOLDER`.
3. Draft `codebook.yaml`. Start with what you have seen. For example, to compare
   fieldwork across reports, one text attribute may be enough. Listing categories
   makes the answer one category by default.

```yaml
purpose: Compare fieldwork across reports.
attributes:
  - id: report_kind
    definition: What kind of fieldwork the text describes.
    categories:
      - id: excavation
        definition: The ground was opened.
      - id: survey
        definition: The site was recorded without digging.
```

4. Read [Writing the codebook](references/codebook.md) for mention types, relation
   types, attributes, parents and a complete example. Save before annotating with
   `codebooks save FOLDER --reason "..."`. Say what you saw. Each save writes a new
   version and replaces `guide.md`. Never edit the guide or `versions/`.
5. Follow [Annotating](references/annotations.md) to write `annotations/ID.yaml` for
   each of those texts, then a few new ones. Copy quotes exactly. Use `[]` for none,
   omit what you have not looked at, and leave decisions open with `nothing_fits`
   or `{unsure: 'why'}` when needed.
6. Run `codebooks status FOLDER`. Fix any problems and run it again. Problems in
   annotation files do not block a save. Use `--all` for full lists and details of
   unused entries and entries without `not_when` or examples.
7. Decide what to change. Follow [Revising a saved codebook](references/revision.md)
   and save any changes. Recheck each text listed by `status`, correct its annotation
   file and set `codebook_version` to the new number only after reading it again.
8. Repeat from step 5 with new texts.

All commands default to the current folder.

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

## When to stop

Stop when all of these are true:

- A round of new texts led to nothing being added, retired or restored. The last line of
  `status` counts the new texts since that last happened.
- Those texts were varied, not more of the same.
- No text needs rechecking, and every "nothing fits" and "unsure" has been considered.

If the texts run out first, say that the latest changes were not
tested on new texts, and ask for more.

The count is a signal, not proof. After version 1 it includes the texts you drafted from,
so subtract those. Tell the user how many texts it rests on. Summarize the decisions
they should review and offer `codebooks view`.

Share the latest `guide.md`. Start `codebooks view FOLDER` in the background only
when the user wants to look. Give them the printed link. The page is read-only.

## Things that need the user

Ask before you change the purpose, and before you retire something the user asked for.
Bring them real borderline passages, not abstract questions.
