# What did the excavation uncover?

These two short reports are teaching examples. The first is annotated. The second
is yours to try. Run these commands from the repository root.

```sh
uv run codebooks status examples/monuments
uv run codebooks view examples/monuments
```

## Follow one decision

Open **Read** and select “a long barrow at the northern field edge” in
[r12](texts/r12.txt). Why does it have a length when the definition of
`long_barrow` says nothing about measurements?

1. In the [codebook](codebook.yaml), `long_barrow` has the parent `burial_mound`.
   Every burial mound can have a length, so a long barrow can too.
2. In the [annotation file](annotations/r12.yaml), mention 1 gives the answer
   `length_m: 42`. The words “42 m” are in the next sentence.
3. The relation `found_in` goes from the axe (mention 2) to the barrow (mention 1).
   The [guide](guide.md) explains which mentions can go at each end.

In **Review**, compare the two decisions left open. “Its eastern end” is a part
of the monument, and no mention type fits it. The pottery is a different problem.
Both periods are in the codebook, but the evidence is uncertain. Answering with
both would say the site dates to both periods. That is more than the report says.

Before adding a mention type, ask whether the comparison needs to distinguish
parts of monuments. One useful question for the user is “Would you compare where
inside each mound the finds were made?”

## Try the next report with an agent

Make a practice copy so you can repeat the exercise.

```sh
cp -R examples/monuments practice-monuments
```

Give your agent this prompt, or follow it yourself. In a clone, use
`uv run codebooks` for the CLI.

> Work only in practice-monuments. Run status and read the purpose, the guide,
> and r12 alongside its annotation file. Read r13 and write annotations/r13.yaml
> using version 1. Explain which words support each answer. Leave r12 and the
> codebook unchanged. Run status again and explain what still needs my judgement.

<details>
<summary>Compare your annotation file with one possible answer</summary>

```yaml
codebook_version: 1
by: example
mentions:
  - id: 1
    type: burial_mound
    quote: 'a burial mound beside the stream'
    answers:
      length_m: []
relations: []
answers:
  report_kind: survey
  period: bronze_age
```

The report gives no shape, so use the parent. It gives no length and describes
no finds. Both empty lists show that you looked. Leaving out `length_m` would
tell the next reader that the question still needs attention.

Expect two annotated texts and both decisions from r12 still left open. The
stopping signal includes r12, which informed the draft. Only r13 tested it on
a new text, so keep looking for more varied reports.

</details>
