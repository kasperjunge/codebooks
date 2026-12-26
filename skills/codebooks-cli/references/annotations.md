# Annotating

For the [excavation report and codebook](codebook.md), write `annotations/r12.yaml`.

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
