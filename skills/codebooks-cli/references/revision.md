# Revising a saved codebook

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
