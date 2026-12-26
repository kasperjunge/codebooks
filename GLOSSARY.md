# codebooks

The words we use for developing a codebook from texts. One word per idea. The words
under _Avoid_ mean something else here, or mean different things in different fields.

What other fields call these things is in
[wiki/terms-and-practices.md](wiki/terms-and-practices.md). The last section here lists
the field words people are most likely to bring up.

## Language

### People

**User**:
The person the codebook is made for. The user decides the **purpose**.
_Avoid_: client, owner

**Agent**:
The AI that reads the **texts**, writes the **codebook** and **annotates**.
_Avoid_: model, LLM, assistant

**Annotator**:
Whoever wrote an **annotation file**. Usually the **agent**, but a person can be one.
_Avoid_: coder, labeller, rater

### The codebook

**Purpose**:
One to three sentences on what the annotated **texts** will be used for. It decides which
distinctions matter.
_Avoid_: goal, task, meta-characteristic

**Codebook**:
A description of what to mark in a set of **texts**, which questions to answer about them,
and how to decide. It is a blank form; an **annotation file** is the form filled in.
_Avoid_: schema, scheme, taxonomy, ontology, tagset, label set, guidelines

**Entry**:
One thing a **codebook** defines: a **mention type**, a **relation type**, an
**attribute** or a **category**.
_Avoid_: code, concept, class, item

**Mention type**:
A kind of thing to mark in a **text**, such as a burial mound.
_Avoid_: entity type, class, label, tag, type (alone)

**Relation type**:
A kind of link between two **mentions**, such as "found in".
_Avoid_: link type, relationship, predicate, type (alone)

**Attribute**:
A question about a whole **text**, a **mention** or a **relation**.
_Avoid_: field, feature, slot, property, dimension, variable, facet

**Text attribute**:
An **attribute** about a whole **text**, rather than about a **mention** or a **relation**.
_Avoid_: document label, top-level attribute

**Category**:
One possible **answer** to an **attribute**. Never a **mention type**.
_Avoid_: class, label, option, choice, value

**Answer kind**:
What an **attribute** is answered with: **categories**, a number or free text.
_Avoid_: answer type, data type

**Parent**:
The **entry** that another **mention type** or **category** is a kind of. A **mention** of
a **subtype** is also of its parent, and gets the parent's **attributes**.
_Avoid_: supertype, broader, superclass

**Subtype**:
A **mention type** or **category** with a **parent**.
_Avoid_: child, subclass, narrower

**Directed**:
Said of a **relation type** whose two ends cannot be swapped.
_Avoid_: asymmetric, ordered

**Id**:
The name of an **entry** in the files. It never changes.
_Avoid_: key, slug

**Name**:
The readable name of an **entry**. It can change.
_Avoid_: label, title

**Definition**:
What an **entry** is. For a **subtype**: the **parent**, plus what sets it apart.
_Avoid_: description

**Use when**:
When to choose an **entry**.
_Avoid_: inclusion criteria, coding rule, scope note

**Not when**:
When not to choose an **entry**, and which neighbour to choose instead.
_Avoid_: exclusion criteria, negative example, counter-example

**Example**:
A **quote** from a **text** that shows an **entry** in use.
_Avoid_: anchor example, sample

### Annotations

**Text**:
One piece of writing to annotate. It never changes.
_Avoid_: document, instance, record, item, source

**Annotate**:
To fill in the **codebook** for one **text**.
_Avoid_: code, label, tag, classify

**Annotation file**:
Everything one **annotator** recorded about one **text**, following one **version**.
_Avoid_: annotation, annotations, label set, coding

**Mention**:
One place in a **text** where a thing is mentioned, with exactly one **mention type**. Three
places that name the same thing are three mentions.
_Avoid_: entity, span, annotation, label, instance

**Relation**:
One link between two **mentions** in the same **text**.
_Avoid_: link, relationship, edge

**Answer**:
What an **annotation file** says for one **attribute**: **categories**, numbers or text, or
**left open**.
_Avoid_: value, label, response

**Quote**:
The exact words of a **text** that a **mention** or an **example** points to.
_Avoid_: span, extent, selection, highlight

**Occurrence**:
Which match of a **quote** is meant, when the words appear more than once in the **text**.
_Avoid_: index, position

### Signals

**Nothing fits**:
The **annotator** looked, and the **codebook** has nothing for it. Something may be missing.
_Avoid_: other, none, out of scope, no relation

**Unsure**:
The **annotator** looked and could not decide, for a stated reason. A **definition** may be
unclear.
_Avoid_: don't know, abstain, uncertain, ambiguous

**Left open**:
An **answer**, **mention type** or **relation type** given as **nothing fits** or **unsure**.
_Avoid_: open, missing, blank

**Not looked at**:
Something the **codebook** asks for that an **annotation file** leaves out. Work left to do,
not an **answer**.
_Avoid_: missing, unanswered, none, empty

**None**:
An empty list as an **answer**: the **annotator** looked and there is nothing, and the
**codebook** allows that.
_Avoid_: nothing fits, not looked at

### Versions and revision

**Draft**:
The **codebook** being edited, before it is saved. It is in `codebook.yaml`.
_Avoid_: working copy, current codebook

**Version**:
A saved **codebook**, with a number and a **reason**. An **annotation file** names the
version it follows.
_Avoid_: snapshot, release, revision

**Reason**:
Why a **version** was saved: what was seen, not only what was done.
_Avoid_: message, commit message, changelog

**Retire**:
To stop using an **entry** of a saved **version** while keeping it, so old **annotation
files** keep their meaning. It can name what replaced it.
_Avoid_: delete, remove, deprecate

**Restore**:
To take a **retired** **entry** back into use.
_Avoid_: unretire, revive

**Change**:
Any difference between two **versions**, or between the **draft** and the latest
**version**.
_Avoid_: edit, modification, diff

**Change in meaning**:
A **change** that can alter how an **entry** is applied, such as its **definition**,
**parent** or ends.
_Avoid_: change (alone), semantic change

**Rewording**:
A **change** that cannot alter how an **entry** is applied: its **name**, **examples** or
retirement **reason**.
_Avoid_: cosmetic change, rename

**Structural change**:
Adding, **retiring** or **restoring** an **entry**. Merges and splits are structural.
_Avoid_: breaking change, major change

**Merge**:
To **retire** one **entry** and widen another to cover it.
_Avoid_: combine, collapse

**Split**:
To add new **entries** and **retire** the old one, replaced by them.
_Avoid_: divide, refine

**Recheck**:
To read a **text** again with a newer **version** and correct its **annotation file**,
because a **change** may make it wrong or incomplete.
_Avoid_: reread, re-annotate, recode, migrate

### Working

**Round**:
One pass of the loop: **annotate** new **texts**, read what needs attention, revise the
**codebook**, save a **version**, **recheck**.
_Avoid_: iteration, cycle, batch, epoch

**Problem**:
A mistake in the files that `status` finds. It says where it is and how to fix it.
_Avoid_: error, mistake, warning, issue

**Stopping signal**:
How many new **texts** have been fully annotated since the last **structural change**. A
signal, not proof, that the **codebook** is done.
_Avoid_: saturation, convergence

**Guide**:
The latest **version** written out for people to read.
_Avoid_: guidelines, documentation, manual

## Words from other fields

People who work with annotation will bring these words. This is what they mean there, and
what to say here.

| Their word | What it usually means | Here |
|---|---|---|
| Text classification | Giving a class to a whole text | One kind of **text attribute**. Marking pieces of text is information extraction |
| Label | The category, or the act of giving it, or any readable name | Say **category**, **mention type**, **answer** or **name** |
| Class | A category to predict, or a group with members | Say **mention type** or **category** |
| Entity | The thing in the world, or a typed piece of text | **Mention** is the piece of text. Things in the world are not modelled |
| Span | A stretch of text | **Quote**. Positions are worked out by the tool |
| Annotation | One mark, or one person's whole output, or the activity | Say **mention**, **relation**, **answer** or **annotation file** |
| Schema, scheme, ontology, taxonomy | The whole set of categories, with differing formality | **Codebook** |
| Annotation guidelines | The instructions for people | Part of the **codebook**: **definition**, **use when**, **not when**, **examples**. The **guide** shows them |
| Code, coding | A category, and applying it (social science) | **Entry**, and **annotate** |
| Multiclass, multilabel | Exactly one class, or any number | An **attribute**'s `min` and `max` |
| Hierarchical classification | Classes in an "is a" tree | **Parent** and **subtype** |
| Other, NEC, out of scope | An answer for what fits nowhere | **Nothing fits** |
| Abstention, reject option | Declining to answer | **Unsure** |
| Coreference | Several mentions of the same thing | Not covered |
| Event, trigger, role, argument | An occurrence with participants in named roles | Not covered. Use **mention types** and **relation types** |
| Discontinuous mention | A mention made of separate pieces | Not covered |
| Inter-annotator agreement | Whether independent people reach the same result | Not covered. There is one **annotation file** per **text** |
| Adjudication, gold standard | Settling disagreements, and the trusted result | Not covered |
| Saturation | New data adds little that is new | The idea behind the **stopping signal** |
| Inductive, deductive coding | Categories built from the text, or decided beforehand | The loop is inductive. The **purpose** comes first |
| Validation | Checking data against a schema | `status`, which reports **problems** |
| Deprecate | Mark as no longer to be used | **Retire** |
