# Writing the codebook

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
        answer: number
        min: 0                    # allow [] if no length is given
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

attributes:                       # questions about the whole text
  - id: report_kind
    definition: What kind of fieldwork the text describes.
    categories:
      - id: excavation
        definition: The ground was opened.
      - id: survey
        definition: The site was recorded without digging.
  - id: period
    definition: The period the site is dated to.
    max: unlimited
    categories:
      - id: neolithic
        definition: Dated to the Neolithic.
      - id: bronze_age
        definition: Dated to the Bronze Age.
```

## Defaults

- Listing `categories` implies `answer: categories`. Otherwise write `answer: number`
  or `answer: text`.
- Each attribute takes exactly one answer by default (`min: 1`, `max: 1`). Set
  `min: 0` to allow none and `max: unlimited` to allow any number. You can also
  set a specific limit, such as `max: 3`. Each limit defaults independently.
- Relations are directed by default. Write `directed: false` when the two ends
  can be swapped.

## Good entries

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
