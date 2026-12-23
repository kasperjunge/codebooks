# Terms and practices in text classification and annotation

Written 2026-12-23. This page records what established fields call things when they
sort, mark up and categorise text, and how they develop and revise a category system.
It describes the field, not this package.

Every claim links to the source it came from. Statements about how common a term is
are the researchers' impressions, not counts. See
[How solid this is](#how-solid-this-is) before relying on a detail.

**Contents**

1. [The short version](#the-short-version)
2. [The same idea in six traditions](#the-same-idea-in-six-traditions)
3. [Machine learning](#machine-learning)
4. [Linguistic annotation](#linguistic-annotation)
5. [Information extraction](#information-extraction)
6. [Annotation tools and formats](#annotation-tools-and-formats)
7. [Knowledge organization and schema languages](#knowledge-organization-and-schema-languages)
8. [Codebooks and learning categories from text](#codebooks-and-learning-categories-from-text)
9. [Other traditions worth knowing](#other-traditions-worth-knowing)
10. [Words that change meaning](#words-that-change-meaning)
11. [Practices for developing and revising a category system](#practices-for-developing-and-revising-a-category-system)
12. [How this package's terms compared on 2026-12-23](#how-this-packages-terms-compared-on-2026-12-23)
13. [How solid this is](#how-solid-this-is)

## The short version

- There is no single vocabulary. Each tradition names the same few ideas differently.
- "Text classification" normally means giving a class to a whole text. Finding pieces
  of text and links between them is called sequence labelling or
  [information extraction][slp21].
- Most traditions separate three things: the possible categories, the rules for
  applying them, and the marks made on an actual text.
- A category is rarely just a name. Codebooks add a definition, rules for when to use
  it and when not to, and [examples][halterman].
- Category systems are expected to change. Hovy and Lavid write that
  "[the codebook is never complete before annotation starts][hovy]".

## The same idea in six traditions

| Idea | Machine learning | Linguistic annotation | Information extraction | Tools | Knowledge organization | Codebooks |
|---|---|---|---|---|---|---|
| One possible category | class, label, category | tag, category, label | entity, relation or event type | type, label, tag | concept, class | code, category |
| The text being worked on | instance, document | primary data | document | document, task, record | document, resource | material, recording unit |
| A piece of text | span, token | extent, span, markable | mention extent, span | span, region | text position selector | segment, coding unit |
| Putting a category on something | labelling | annotation | tagging a mention | annotation, result | indexing, type assertion | coding |
| A property of the marked thing | (rarely named) | attribute, feature | attribute, slot, argument | attribute, feature, field | property, slot | dimension, variable |
| A link between two things | (rarely named) | link | relation | relation | object property | relationship |
| The whole set of categories | label set, taxonomy | tagset | schema, ontology | type system, labeling configuration | taxonomy, concept scheme | category system, codebook |
| The instructions for people | (often none) | annotation guidelines | annotation guidelines | guidelines, instructions | scope notes | codebook, coding guideline |

The cells give typical words. The sections below give sources and exceptions.

## Machine learning

Here the task is to predict a category from a fixed set. The main question is how many
categories one item may get.

| Term | Meaning | Source |
|---|---|---|
| Text classification, text categorization | Assigning predefined categories to a text, normally a whole document | [Sebastiani 2002][sebastiani] |
| Class, category, label | One of the predefined options. The Stanford textbook says "Classes are also called categories or labels" | [Manning et al.][irbook1] |
| Target, output | The value to predict. One item can have several | [scikit-learn glossary][skglossary] |
| Problem type | A tool word for the binary / multiclass / multilabel distinction. There is no settled name; the scikit-learn glossary calls them target types | [scikit-learn guide][skmulti] |
| Binary | Two classes, or one category against its complement | [Sebastiani][sebastiani] |
| Multiclass, single-label, one-of | Exactly one of the classes | [scikit-learn guide][skmulti], [Manning et al.][irbook2] |
| Multilabel, any-of | Any number of classes, including none | [Sebastiani][sebastiani] |
| Multioutput | Several separate choices for one item, each with its own classes | [scikit-learn glossary][skglossary] |
| Hierarchical classification | The classes form a tree or a graph of "is a" links | [Silla & Freitas 2011][silla] |
| Flat classification | The hierarchy is ignored, usually by predicting leaves only | [Silla & Freitas][silla] |
| Full or partial depth labelling | Whether every item is labelled down to a leaf | [Silla & Freitas][silla], [Li et al. 2024][li2024] |
| Sequence labelling, token classification | Giving each token a label | [Jurafsky & Martin ch. 18][slp18] |
| Other, no relation, out-of-scope | An explicit answer for items that fit no real class | [TnT-LLM][tnt], [Larson et al. 2019][larson] |
| Reject option, abstention | The model declines to answer because it is likely to be wrong | [Hendrickx et al. 2024][reject] |

**How many may be chosen.** Sebastiani gives the general form: exactly *k*, at most *k*
or at least *k* [categories][sebastiani]. "Multiclass" normally means exactly one. An
exception is spaCy's span categorizer, which uses "at most one" and still calls it a
[multi-class problem][spacyspancat].

**What a label in a hierarchy implies.** "Is a" is [transitive][silla], so a class
implies its ancestors. Datasets differ in what they write down: leaves only, the full
path, or [any level][li2024]. In partial depth labelling, the lower level is
[unknown][silla].

**How wide the task is.** Kowsari et al. apply text classification at
[document, paragraph, sentence and sub-sentence level][kowsari]. Jurafsky and Martin
place named entity recognition under [sequence labelling][slp18] and relations under
[information extraction][slp21].

## Linguistic annotation

This tradition builds annotated text collections for research. It pays the most
attention to the design process and to whether people annotate alike.

| Term | Meaning | Source |
|---|---|---|
| Primary data | The text or recording being annotated, kept apart from the annotations | [ISO 24617-6][iso6] |
| Extent, span | A stretch of marked text | [Stubbs 2011][stubbs] |
| Markable | The unit that annotations attach to | [Pustejovsky et al.][handbook2] |
| Annotation | Usually one mark: a label with features on one unit. Also the activity, and sometimes everything one person marked | [Ide & Suderman][laf] |
| Tag, label | The category name | [Ide][ideintro] |
| Tagset | The list of allowed tags | [Klie et al.][klie] |
| Attribute, feature | A named property with a value | [Müller 2006][mmax2] |
| Extent tag, link tag | A tag that marks text; a tag that connects two extent tags | [Stubbs 2011][stubbs] |
| Entity structure, link structure | A markable with information about it; a semantic relation between such units | [Bunt 2015][bunt2015] |
| Annotation layer | A group of annotations of one kind. There is no standard definition | [Ide & Suderman][laf] |
| Standoff annotation | Annotations stored apart from the text and pointing into it. The alternative is inline | [ISO 24617-6][iso6] |
| Annotation scheme | The overall design of what may be annotated | [Finlayson & Erjavec][finlayson] |
| Annotation guidelines | Prose instructions for applying the scheme | [Klie et al.][klie] |
| Adjudication | Settling differences between annotators | [Hovy & Lavid][hovy] |
| Gold standard | The final, trusted annotations | [Finlayson & Erjavec][finlayson] |

**Scheme, schema, specification, guidelines.** Authors draw these lines differently:

- Finlayson and Erjavec put theory, model, specification and guidelines all
  [inside the scheme][finlayson].
- Klie et al. keep them apart: the scheme "defines the annotation labels; the guidelines
  describe how to decide when to apply [which label][klie]".
- Ide and Suderman use "schema" for a formal specification
  [of the annotation scheme][laf].

"Scheme" is the usual word in this tradition. "Schema" is the usual word in recent
information extraction with language models, such as [GoLLIE][gollie].

**Abstract and concrete syntax.** Bunt separates the possible annotation structures from
the [format they are written in][bunt2015]. The same structure can then be stored in
several formats.

## Information extraction

This tradition turns text into structured facts: who, what, where and how they relate.

| Term | Meaning | Source |
|---|---|---|
| Entity | "An object or set of objects in the world" | [ACE entities][aceent] |
| Mention, entity mention | "A reference to an entity": one occurrence in the text | [ACE entities][aceent], [Rich ERE][ere] |
| Named entity | A phrase containing a name. Here the phrase itself is called the entity | [CoNLL-2003][conll] |
| Coreference | Several mentions refer to the same entity | [ACE program][aceprog] |
| Entity linking | Matching a mention to an entry in a knowledge base | [Kolitsas et al. 2018][linking] |
| Entity type, subtype | The kind of entity, such as person or organization | [ACE program][aceprog] |
| Relation | A typed link, normally an ordered pair | [ACE relations][acerel] |
| Relation mention | One place in the text that expresses a relation | [Rich ERE][ere] |
| Argument | A participant or value in a relation or event | [ACE events][aceev] |
| Role | The part an argument plays, such as agent or place | [ACE program][aceprog] |
| Symmetric relation | A relation where the order carries no meaning | [SciERC][scierc] |
| Event | "A specific occurrence involving participants" | [ACE events][aceev] |
| Trigger | The word that most clearly expresses the event | [ACE events][aceev] |
| Slot, filler | A named attribute, and the value found for it | [TAC KBP][kbp] |
| Schema | The types, roles and constraints that say what to extract | [GoLLIE][gollie] |
| Ontology | Here often just the list of types, without formal logic | [Light to Rich ERE][light] |

**Entity or mention.** The strict distinction is: if a text names Anna three times, that
is three mentions of one entity. The ACE and Rich ERE guidelines, coreference work and
entity linking all depend on it. Named entity recognition and many tools use "entity"
loosely for the typed piece of text. brat does both: its configuration says entities,
while its documentation describes the marked text as an [entity mention][bratstandoff].

**Events are usually separate.** Guidelines treat an event as a third kind of object,
with a trigger and arguments in named roles. Tools may still store triggers and entities
[in the same format][bratstandoff].

**Mentions made of several pieces.** "North and South America" contains the split mention
"North America". brat [supports split spans][bratstandoff], and there is
[research on finding them][disc]. Others avoid them. The TimeML guidelines give
[strategies for not creating them][timeml], starting with marking only the head word.

**Types at different depths.** MAVEN asks for the most fine-grained event type, and uses
coarse types only for rare events [with no suitable fine type][maven].

**Evidence.** Some datasets record where a fact is stated. DocRED marks
[supporting evidence][docred] for its relations.

## Annotation tools and formats

These are the names people meet in software.

| Tool | The category | One mark | A property | The whole definition |
|---|---|---|---|---|
| [brat][bratconf] | type | annotation | attribute | configuration |
| [Label Studio][lsgloss] | label, choice | region and [result][lsexport] | a control shown per region | labeling configuration |
| [Prodigy][prodigy] | label | span, relation | not found | label scheme |
| [doccano][doccano] | category, span or relation type | category, span, relation | none | project settings |
| [INCEpTION][inception] | tag, in a layer | annotation | feature | layers and tagsets |
| [UIMA][uimacas] | type | feature structure | feature | type system |
| [GATE][gate] | annotation type | annotation | feature | annotation schema |
| [spaCy][spacydoc] | label | span | not covered | not covered |
| [Hugging Face Datasets][hf] | class label name | a value in a row | column | features |
| [Argilla][argilla] | label | response | a separate question | settings |
| [tagtog][tagtog] | entity type | entity | field, also "entity label" | not found |

What they can express:

- **Inherited properties.** In UIMA, a subtype inherits its parent type's features, and
  only [one parent][uimacas] is allowed.
- **Limits on relations.** brat states which types a relation may connect, and whether it
  is [symmetric or transitive][bratconf].
- **Grouping-only categories.** brat can mark a type as [not selectable][bratconf]. Label
  Studio can restrict choices to [leaves][lstax].
- **Overlap.** brat states [which types may overlap][bratconf]. Argilla has
  [a switch for it][argilla].
- **Descriptions.** UIMA allows a description on every [type, feature and allowed
  value][uimadesc].
- **Changing the definition.** Support is thin in the tools read. UIMA has a free-text
  [version][uimadesc]. INCEpTION has [experimental snapshots][inception]. Argilla does not
  allow labels to be changed [after publishing][argilla].

Checking marks against the definition is normally called [validation][bratconf].

The [W3C Web Annotation model][w3canno] is the web standard. An annotation connects a
body (what is said) to a target (what it is said about). Its text positions include the
start character and exclude the end character.

## Knowledge organization and schema languages

Three neighbouring traditions meet here: thesauri and taxonomies from libraries,
ontologies from the semantic web, and languages for checking data.

| Term | Meaning | Source |
|---|---|---|
| Concept | "A unit of thought", separate from the words that name it | [SKOS reference][skosref] |
| Concept scheme | A collection of concepts | [SKOS reference][skosref] |
| Preferred and alternative label | The chosen name, and its synonyms | [SKOS reference][skosref] |
| Definition | "A complete explanation of the intended meaning" | [SKOS primer][skosprimer] |
| Scope note | How the concept is applied and where its limits are | [Z39.19][z3919] |
| Broader, narrower | Links up and down the hierarchy | [SKOS reference][skosref] |
| Taxonomy | A controlled vocabulary arranged in a hierarchy | [Z39.19][z3919] |
| Polyhierarchy | A hierarchy where a concept may have several parents | [Z39.19][z3919] |
| Facet | One of several independent dimensions | [Z39.19][z3919] |
| Ontology | A formal, explicit description of a domain, at the level of meaning | [Gruber][gruber] |
| Class, instance | A group of things, and a member of it | [RDF Schema][rdfs] |
| Object property | A kind of link between things | [OWL 2 primer][owlprimer] |
| Domain, range | The classes at each end of a property | [RDF Schema][rdfs] |
| Disjoint classes | Classes that cannot share a member | [Noy & McGuinness][noy] |
| Cardinality | How many values a property may have | [Noy & McGuinness][noy] |
| Slot, field, attribute | A named property. LinkML treats the words as synonyms | [LinkML][linkmlmodels] |
| Permissible values, enum | A closed list of allowed values | [LinkML][linkmlenums] |
| Abstract class | A class used only for grouping | [LinkML][linkmlinherit] |
| Validation, conformance | Checking data against a schema, and passing the check | [SHACL][shacl] |

**Being something and being about something.** Members of a class
[are instances of it][rdfs]. A concept in a thesaurus is instead used to index documents.
A report filed under "wine" is about wine; it is not a wine.

**Domain and range are a trap.** In RDFS and OWL they lead a system to
[infer a class][owlprimer], not to reject bad data. Schema languages use similar words for
checked rules.

**Writing definitions.** OBO, a family of biomedical ontologies, recommends the form
"[a B that Cs][obodef]": the parent, plus what sets this one apart from its siblings.

**Synonyms.** "Synonyms for the same concept do not represent
[different classes][noy]." They belong on the concept as alternative names.

## Codebooks and learning categories from text

Social scientists have long built category systems by reading text. Work with language
models now borrows both the words and the methods.

| Term | Meaning | Source |
|---|---|---|
| Code | A short tag that captures the meaning of a passage | [Saldaña 2009][saldana] |
| Coding | Assigning codes or categories to units of text | [Krippendorff glossary][kripp] |
| Codebook | The documented set of codes, with descriptions and examples | [Saldaña 2009][saldana] |
| Category system | The whole set of categories | [Mayring 2014][mayring] |
| Coding guideline | Definitions, anchor examples and coding rules for all categories | [Mayring 2014][mayring] |
| Anchor example | A real passage that shows a typical case | [Mayring 2014][mayring] |
| Coding rule | A rule for telling categories apart, often written after a hard case | [Mayring 2014][mayring] |
| Recording unit | The unit that is separately described or coded | [Krippendorff glossary][kripp] |
| Context unit | How much surrounding text a coder may consider | [Krippendorff glossary][kripp] |
| Unitizing | Dividing the text into units | [Krippendorff glossary][kripp] |
| Inductive | Building the categories from the text | [Mayring 2000][mayring2000] |
| Deductive | Applying categories decided beforehand | [Mayring 2000][mayring2000] |
| Constant comparison | Continually comparing new data with existing codes | [Gasson][gasson] |
| Theme | A pattern across the data; a result of analysis, not a tag on one passage | [Braun & Clarke 2021][braun] |
| Saturation | The point where new data adds little or nothing new | [Guest et al. 2020][guest] |
| Meta-characteristic | The starting point, drawn from the purpose, that all others must follow | [Nickerson et al. 2013][nickerson] |

Mayring uses "coding unit" for the [smallest codable piece of text][mayring] and defines
"context unit" as the largest piece that can fall under one category. This conflicts with
Krippendorff.

**Names for learning categories automatically.** None is the single established one:

| Name | What it stresses | Source |
|---|---|---|
| Schema induction | Finding entity, relation and event types. In event research it can mean the typical course of events | [SCOPE and SCION][scope] |
| Taxonomy generation | Proposing labels and updating them in batches | [TnT-LLM][tnt] |
| Ontology learning | Terms, hierarchies and other relations | [LLMs4OL][llms4ol] |
| Concept induction | High-level concepts with explicit inclusion criteria | [LLooM][lloom] |
| Codebook evolution | Improving rules from results and disagreements | [SCALE][scale] |
| Guideline refinement | Annotate, study the errors, rewrite, repeat | [Kim et al. 2026][kim] |

## Other traditions worth knowing

**REFI-QDA**, the exchange format for qualitative coding software, has a very clean
[vocabulary][refi]. A *Code* is the category. A *Coding* is the application of a code to
something. A *Selection* is an identified part of a source. Every code has an identifier
separate from its name, and a flag that says whether it may be used directly.

**FoLiA**, a format for linguistic annotation, uses "class" for the category and keeps
classes in a [set definition][folia] outside the document. Classes can be nested, and both
inner nodes and leaves are valid. Its "entity" covers
[all kinds of multi-word expressions][foliaent].

**BioC**, for biomedical text, separates document, passage, sentence, annotation and
[relation][bioc]. An annotation can have several locations. A relation can have any number
of members, each with a role.

**TEI**, for digital editions, has a taxonomy of nested [categories][teicat], each with a
description. Its "span" is itself an [interpretation attached to text][teispan], not a
bare range.

**Argument mining** marks major claims, claims and premises as pieces of text, and links
them with [support and attack relations][stab]. Claims are stated rather than mentioned,
which shows a limit of the word "mention". Work on [propaganda techniques][propaganda]
marks "fragments" in a similar way.

**Dialogue acts** (ISO 24617-2) mark [functional segments][dialogue]: the smallest
stretches that have a communicative function. Segments may overlap or be split, and can
be cut differently for each dimension. The standard itself was not opened.

**Links between texts.** Cross-document Structure Theory has a
[set of relationships between documents][cst], including contradiction, citation and
summary. Natural language inference labels [pairs of sentences][snli] as entailment,
contradiction or neither.

## Words that change meaning

| Word | Meanings |
|---|---|
| Annotation | One mark ([brat][bratstandoff], [GATE][gate], [W3C][w3canno]). One annotator's whole output ([Label Studio][lsgloss]). Notes about a schema itself ([OWL][owlprimer]) |
| Label | The category or its name ([Manning et al.][irbook1]). The assignment of it ([doccano's code][doccano]). Any human-readable name ([SKOS][skosref]) |
| Entity | A thing in the world ([ACE][aceent]). A typed piece of text ([CoNLL-2003][conll]). A knowledge base entry ([entity linking][linking]). Any named part of an ontology ([OWL][owlsyntax]) |
| Class | A category ([Manning et al.][irbook1]). A group with members ([RDFS][rdfs]). In ACE, "entity class" is the [kind of reference][aceent], such as specific or generic |
| Multi-class | Exactly one ([scikit-learn][skmulti]). At most one ([spaCy spans][spacyspancat]). Possibly several ([LightTag][lighttag]) |
| Taxonomy | A hierarchy ([Z39.19][z3919]). Parallel dimensions with one value each ([Nickerson][nickerson]). Labels plus the rules that decide between them ([Qiu et al.][qiu]) |
| Ontology | A formal model of a domain ([Gruber][gruber]). A list of types ([Rich ERE][light]) |
| Schema | Everything that may be annotated ([GoLLIE][gollie]). One annotation type per file ([GATE][gate]). How an event scenario unfolds ([event schemas][eventschema]) |
| Field | A property of a marked thing ([tagtog][tagtog]). The input shown to the annotator ([Argilla][argilla]) |
| Feature | A property of an annotation ([INCEpTION][inception]). A dataset column ([Hugging Face][hf]) |
| Attribute | A flag on an annotation ([brat][bratconf]). A product property ([OpenTag][opentag]) |
| Facet | An independent dimension ([Z39.19][z3919]). A restriction on a slot ([Noy & McGuinness][noy]) |
| Coding unit | The same as a recording unit ([Krippendorff][kripp]). The smallest codable piece ([Mayring][mayring]) |
| Document-level | A label on the whole text. Or relations across sentences within one text ([DocRED][docred]) |

## Practices for developing and revising a category system

### State the purpose first

Nickerson et al. begin with the [meta-characteristic][nickerson], which follows from the
purpose and the intended users. It decides which distinctions matter. Without one, there
is no reason to prefer one valid distinction over another.

### Write a full entry for each category

| Part | Halterman & Keith | Mayring | SKOS and thesauri |
|---|---|---|---|
| Name | [label][halterman] | category | [preferred label][skosref] |
| Meaning | definition | [definition][mayring] | [definition][skosprimer] |
| When to use it, when not | clarification, negative clarification | coding rule | [scope note][z3919] |
| Examples | positive and negative | anchor example | [example][skosprimer] |

MacQueen et al. (1998) are usually cited for a six-part entry: code, brief definition,
full definition, when to use, when not to use, and examples. The paper could not be
opened; the list comes from [reading notes][macqueennotes].

A good exclusion [names the neighbouring category][potato] to use instead.

### Work in a loop

- **MAMA** (model, annotate, model, annotate) is the inner loop for
  [developing a scheme][handbook2]. Bunt describes the steps as model, annotate, evaluate,
  [revise][bunt2015].
- **MATTER** is the wider cycle: model, annotate, train, test, evaluate, [revise][handbook2].
- **Inductive category development** revises categories
  [within a feedback loop][mayring2000] as the text is read.
- **TnT-LLM** has a model evaluate the taxonomy on new data, identify issues and
  [modify it][tnt].

Hard cases are a common trigger for revision. Mayring adds a [new coding rule][mayring] when one is
decided. Co-DETECT looks for [edge cases][codetect] the codebook describes poorly.

### Diagnose before changing

An error does not always mean that the category is wrong. One 2026 paper separates model
errors, repairable codebook defects, wrong reference labels, and disagreements that need
a [new substantive rule][f1].

Disagreement is not always a fault either. Plank uses "[human label variation][plank]" for
plausible differences between annotators. Röttger et al. separate
[descriptive annotation][rottger], which surveys what annotators believe, from
prescriptive annotation, which encodes one belief in the guidelines.

### Name and record each revision

Qiu et al. name the repairs: [clarify, merge, split, add, remove, rename][qiu], and add a
rule or example. Each is tied to a diagnosis and kept in a revision record. SKOS separates
notes about [significant changes][skosprimer] from notes about fine-grained ones.

They also warn about a danger: categories can be revised until annotators agree, which
[removes meaningful distinctions][qiu].

### Keep "nothing fits" apart from "don't know" and "not looked at"

A missing answer can mean three things:

| Situation | How it is handled |
|---|---|
| No category fits | An explicit [Other][tnt], [out-of-scope][larson] or "no relation" answer |
| The annotator or model is unsure | [Abstention][reject], a fact about the annotator and not the text |
| Nobody looked | Needs its own record, or it looks like the first case |

TnT-LLM uses the share of items placed in "Other" to measure coverage:
"[The lower this proportion, the higher the taxonomy coverage][tnt]."

"Other" is contested as a category. Cimino argues for rejecting
["Not Elsewhere Classified"][cimino] in medical vocabularies.

### Decide when to stop

| Tradition | Stopping rule |
|---|---|
| Information systems | [Ending conditions][nickerson]. The objective ones include: nothing added, merged or split in the last round, and at least one object under every characteristic. The subjective ones include concise and robust. All objects, or a representative sample, must have been examined |
| Qualitative research | [Saturation][guest]: new data adds little or no new information. Some researchers [question it][braun] for thematic analysis |
| Guideline refinement | Performance is satisfactory or [no longer improves][kim] |

### Give each category a stable identifier

Cimino writes that using a name as the identifier "limits our ability to alter the
[preferred name][cimino] when necessary". The remedy is an identifier that carries no
meaning.

Traditions differ on changing the meaning:

- **Strict.** In OBO, a change that would substantially change what a term refers to
  [requires a new term][obostable].
- **Permissive.** SKOS allows a history note to record
  [significant changes to the meaning][skosprimer].

### Retire categories instead of deleting them

LinkML deprecates in [two steps over two releases][linkmldep] and records a replacement
where there is one. OBO keeps the old term and points to [what replaced it][obostable].

### Version the system and re-code old work

- Finlayson and Erjavec list tracking guideline versions and
  [updating older annotations][finlayson] as tasks in their own right.
- Mayring says that if the category system changes, the complete material
  [must be worked through again][mayring]. He says this about building categories
  inductively, where revision comes early, so it is not a rule for every later edit.
- Flouris et al. separate *evolution*, changing the system, from
  *[versioning][flouris]*, managing its variants.

It is a reasonable inference, not a sourced rule, that a merge can be applied to old
annotations automatically, while a split requires reading the text again.

### Measure agreement, and know what it shows

**Inter-annotator agreement** tells you whether independent people reach the same result.
It is needed to show that a scheme is valid, but
[cannot ensure validity][artstein] by itself. Two people can agree on a poor scheme.

When annotators must both find the pieces and label them, a measure of labels alone is not
enough. Mathet et al. propose [gamma][gamma], which measures both together.

A check against the schema shows only that the form is right, not that the categories can
be applied consistently.

### Settle differences

In **adjudication**, an expert or an extra annotator decides the
[remaining disagreements][hovy]. The result is the gold standard. Klie et al. find that
[majority voting][klie] is the most common method in practice.

## How this package's terms compared on 2026-12-23

This describes the first design of the package, `text_classification/definition.py`, as it
was on the date above. It has since been replaced by `codebooks`, partly because of this.

| Term here | Compared with the field |
|---|---|
| `Entity` | Defined as the thing itself, but identified by its Span and with no coreference. In [ACE terms][aceent] that is a mention |
| `multi-class` | Here at most one. Normally [exactly one][skmulti] |
| `ClassType` | No source opened uses this name for the distinction. "Problem type" is the nearest, and it is a [tool word][skmulti] |
| `Label` | Here the assignment of a Class. Often the [category itself][irbook1], though doccano's code [uses it as we do][doccano] |
| Annotation | Here a set of Labels. In most data models [one mark][laf] |

`Document`, `Span`, `Relation`, `Class`, `Field` and `AnnotationSchema` are recognisable.
UIMA's [types with inherited features][uimacas] are a close precedent for `Class` and
`Field`.

## How solid this is

**How it was made.** Six AI researchers each covered one tradition. Two AI fact-checkers
then tried to refute the main claims, and a third looked for gaps. They found no invented
sources, but corrected several conclusions. This page uses the corrected versions. Not
every claim was checked twice.

**Not opened:**

- Pustejovsky and Stubbs' book on annotation. Its ideas are taken from a related
  handbook chapter and papers.
- MacQueen et al. 1998. Only reading notes were seen.
- The paid ISO standards 24612, 24617-2 and 25964. ISO 24617-6 was read from a copy on an
  author's page.
- Schreier's work on coding frames, and Corbin and Strauss 1990.
- Krippendorff's main text. Only the glossary was read.

**Read in part or from a copy:**

- The ACE guidelines, the Stanford textbook, Silla and Freitas, tagtog and LightTag were
  read from Internet Archive copies.
- Saldaña was read as excerpts from the 2009 first edition.
- Constant comparison rests on a secondary source.
- The Prodigy page was read partly through a summarising tool.

**Judgement, not evidence:**

- How common or dominant a term is.
- Statements that no source or tool uses a term. They cover only what was opened.
- The cross-tradition table. It matches words by role, and the ideas do not line up
  exactly.
- The remark that one valid distinction cannot be preferred without a purpose, and that
  "nobody looked" needs its own record.

**Recent sources.** Several papers on language models are from 2025 and 2026. Their terms
may not last.

[sebastiani]: https://arxiv.org/pdf/cs/0110053
[irbook1]: https://web.archive.org/web/2020id_/https://nlp.stanford.edu/IR-book/html/htmledition/the-text-classification-problem-1.html
[irbook2]: https://web.archive.org/web/2020id_/https://nlp.stanford.edu/IR-book/html/htmledition/classification-with-more-than-two-classes-1.html
[skglossary]: https://scikit-learn.org/stable/glossary.html
[skmulti]: https://scikit-learn.org/stable/modules/multiclass.html
[silla]: https://web.archive.org/web/2020id_/https://www.cs.kent.ac.uk/people/staff/aaf/pub_papers.dir/DMKD-J-2010-Silla.pdf
[li2024]: https://arxiv.org/pdf/2412.12744
[slp18]: https://web.stanford.edu/~jurafsky/slp3/18.pdf
[slp21]: https://web.stanford.edu/~jurafsky/slp3/21.pdf
[tnt]: https://arxiv.org/pdf/2403.12173
[larson]: https://arxiv.org/pdf/1909.02027
[reject]: https://arxiv.org/pdf/2107.11277
[spacyspancat]: https://spacy.io/api/spancategorizer
[kowsari]: https://arxiv.org/pdf/1904.08067
[iso6]: https://let.uvt.nl/general/people/bunt/docs/ISO-24617-6.pdf
[stubbs]: https://aclanthology.org/W11-0416.pdf
[handbook2]: https://let.uvt.nl/general/people/bunt/docs/AnnotationHandbookChapter2.pdf
[laf]: https://www.cs.vassar.edu/~ide/papers/ide-suderman-LRE-LAF.pdf
[ideintro]: https://www.cs.vassar.edu/~ide/papers/handbook-intro.pdf
[klie]: https://arxiv.org/pdf/2307.08153
[mmax2]: https://aclanthology.org/W06-2712.pdf
[bunt2015]: https://aclanthology.org/W15-0201.pdf
[finlayson]: https://arxiv.org/pdf/1602.05753
[hovy]: https://www.cs.cmu.edu/~hovy/papers/10KNS-annotation-Hovy-Lavid.pdf
[artstein]: https://aclanthology.org/J08-4004.pdf
[gollie]: https://arxiv.org/pdf/2310.03668
[aceent]: https://www.ldc.upenn.edu/sites/www.ldc.upenn.edu/files/english-entities-guidelines-v6.6.pdf
[acerel]: https://www.ldc.upenn.edu/sites/www.ldc.upenn.edu/files/english-relations-guidelines-v6.2.pdf
[aceev]: https://www.ldc.upenn.edu/sites/www.ldc.upenn.edu/files/english-events-guidelines-v5.4.3.pdf
[aceprog]: https://aclanthology.org/L04-1011.pdf
[ere]: https://tac.nist.gov/2016/KBP/guidelines/summary_rich_ere_v4.2.pdf
[light]: https://aclanthology.org/W15-0812.pdf
[conll]: https://aclanthology.org/W03-0419.pdf
[linking]: https://aclanthology.org/K18-1050.pdf
[scierc]: https://aclanthology.org/D18-1360.pdf
[kbp]: https://tac.nist.gov/2012/KBP/task_guidelines/TAC_KBP_Slots_V2.4.pdf
[disc]: https://aclanthology.org/2020.acl-main.520.pdf
[timeml]: https://timeml.github.io/site/publications/timeMLdocs/annguide_1.2.1.pdf
[maven]: https://arxiv.org/pdf/2004.13590
[docred]: https://aclanthology.org/P19-1074.pdf
[opentag]: https://arxiv.org/pdf/1806.01264
[eventschema]: https://arxiv.org/pdf/2302.13048
[bratstandoff]: https://brat.nlplab.org/standoff.html
[bratconf]: https://brat.nlplab.org/configuration.html
[lsgloss]: https://labelstud.io/guide/glossary
[lsexport]: https://labelstud.io/guide/export
[lstax]: https://labelstud.io/tags/taxonomy
[prodigy]: https://prodi.gy/docs/text-classification
[doccano]: https://raw.githubusercontent.com/doccano/doccano/master/backend/labels/models.py
[inception]: https://eclipse-inception.github.io/releases/40.0/docs/user-guide.html
[uimacas]: https://apache.googlesource.com/uima-uimaj/+/dc50e5f9af26196e0788ac7244ba0bdb90d0a590/uimaj-documentation/src/docs/asciidoc/ref/ref.cas.adoc
[uimadesc]: https://apache.googlesource.com/uima-uimaj/+/dc50e5f9af26196e0788ac7244ba0bdb90d0a590/uimaj-documentation/src/docs/asciidoc/ref/ref.xml.component_descriptor.adoc
[gate]: https://gate.ac.uk/sale/tao/splitch5.html
[spacydoc]: https://spacy.io/api/doc
[hf]: https://huggingface.co/docs/datasets/about_dataset_features
[argilla]: https://docs.argilla.io/latest/how_to_guides/dataset/
[tagtog]: http://web.archive.org/web/20240809023614/https://docs.tagtog.com/anndoc.html
[lighttag]: http://web.archive.org/web/20230925110924/https://www.lighttag.io/help/articles/4338741-defining-a-schema/
[w3canno]: https://www.w3.org/TR/annotation-model/
[skosref]: https://www.w3.org/TR/skos-reference/
[skosprimer]: https://www.w3.org/TR/skos-primer/
[z3919]: https://www.anzsi.org/wp-content/uploads/2019/05/z39-19-2005r2010.pdf
[gruber]: https://tomgruber.org/writing/definition-of-ontology/
[rdfs]: https://www.w3.org/TR/rdf-schema/
[owlprimer]: https://www.w3.org/TR/owl2-primer/
[owlsyntax]: https://www.w3.org/TR/owl2-syntax/
[noy]: https://protege.stanford.edu/publications/ontology_development/ontology101-noy-mcguinness.html
[linkmlmodels]: https://linkml.io/linkml/schemas/models.html
[linkmlenums]: https://linkml.io/linkml/schemas/enums.html
[linkmlinherit]: https://linkml.io/linkml/schemas/inheritance.html
[linkmldep]: https://linkml.io/linkml/howtos/deprecating-elements.html
[shacl]: https://www.w3.org/TR/shacl/
[obodef]: https://obofoundry.org/principles/fp-006-textual-definitions.html
[obostable]: https://obofoundry.org/principles/fp-019-term-stability.html
[cimino]: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3415631/
[saldana]: https://cfacaa.human.cornell.edu/dea.arl/linked%20docs/Coding%20Manual_excerpts.pdf
[kripp]: https://methods.sagepub.com/book/mono/embed/content-analysis-4e/back-matter/i2137
[mayring]: https://d-nb.info/1191589749/34
[mayring2000]: https://qualitative-research.net/index.php/fqs/article/download/1089/2386
[gasson]: https://cci.drexel.edu/faculty/sgasson/Pubs/SG-RigorInGT.pdf
[braun]: https://www.sfu.ca/~palys/Braun&Clarke-2021-ReflexiveThematicAnalysis.pdf
[guest]: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0232076
[nickerson]: https://opus.bibliothek.uni-augsburg.de/opus4/frontdoor/deliver/index/docId/93439/file/93439.pdf
[halterman]: https://arxiv.org/pdf/2407.10747
[macqueennotes]: https://kksgandhi.github.io/personal_site/Team_Based_Qualitative_Analysis-Macqueen.html
[potato]: https://www.potatoannotator.com/docs/guides/qualitative-codebook-development
[scope]: https://arxiv.org/pdf/2607.21610
[llms4ol]: https://arxiv.org/pdf/2307.16648
[lloom]: https://arxiv.org/pdf/2404.12259
[scale]: https://arxiv.org/pdf/2502.10937
[kim]: https://arxiv.org/pdf/2605.20809
[codetect]: https://arxiv.org/pdf/2507.05010
[f1]: https://arxiv.org/pdf/2611.08846
[qiu]: https://arxiv.org/pdf/2612.02935
[plank]: https://arxiv.org/pdf/2211.02570
[rottger]: https://aclanthology.org/2022.naacl-main.13.pdf
[gamma]: https://aclanthology.org/J15-3003.pdf
[flouris]: https://www.maxapress.com/data/article/ker/preview/pdf/S0269888908001367.pdf
[refi]: https://openqda.github.io/refi-tools/docs/standard/REFI-QDA-1-5.pdf
[folia]: https://folia.readthedocs.io/en/latest/set_definitions.html
[foliaent]: https://folia.readthedocs.io/en/latest/entity_annotation.html
[bioc]: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3889917/
[teicat]: https://tei-c.org/release/doc/tei-p5-doc/en/html/ref-category.html
[teispan]: https://tei-c.org/release/doc/tei-p5-doc/en/html/AI.html
[stab]: https://aclanthology.org/J17-3005.pdf
[propaganda]: https://aclanthology.org/D19-1565.pdf
[dialogue]: https://dialogbank.lsv.uni-saarland.de/wp-content/uploads/2015/12/MMI-standards-bookchapter_v06.pdf
[cst]: https://aclanthology.org/W00-1009.pdf
[snli]: https://aclanthology.org/D15-1075.pdf
