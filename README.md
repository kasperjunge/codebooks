# text-classification

A precise definition of text annotation and classification, as a Python package, with
verifiers that enforce it. It has no dependencies.

## Concepts

| Concept | In short |
|---|---|
| **Document** | The text |
| **Span** | A contiguous piece of the text |
| **Entity** | A thing that a Span mentions |
| **Relation** | A link between two Entities or two Documents, directed or undirected |
| **Class** | A name with a definition, possibly with a parent and Fields |
| **Field** | A property that things of a Class can have: Classes, a number or free text |
| **Label** | A Class given to a Document, Entity or Relation |
| **Annotation Schema** | The Classes to use in a task, and how many of them one thing can get |

An annotation is a set of Labels.

The exact rules are in the docstrings in
[definition.py](src/text_classification/definition.py).

## Example

```python
from text_classification import (
    AllowedClasses,
    AllowedRelation,
    AnnotationSchema,
    Class,
    DirectedRelation,
    Document,
    Entity,
    Label,
    Span,
    verify_annotation,
    verify_schema,
)

person = Class("person", "A named human being.")
place = Class("place", "A named location.")
lives_in = Class("lives_in", "The person has their home in the place.")

schema = AnnotationSchema(
    entities=(AllowedClasses("multi-class", (person, place)),),
    relations=(
        AllowedRelation(
            person, place, directed=True, allowed=AllowedClasses("binary", (lives_in,))
        ),
    ),
)
assert verify_schema(schema) == []

document = Document("d1", "Anna lives in Aarhus.")


def entity(quote):
    start = document.text.index(quote)
    return Entity(Span(document, start, start + len(quote)))


anna, aarhus = entity("Anna"), entity("Aarhus")
annotation = {
    Label(anna, person),
    Label(aarhus, place),
    Label(DirectedRelation(anna, aarhus), lives_in),
}
assert verify_annotation(annotation, schema) == []
```

An object that is wrong in itself, such as an empty Span, raises `ValueError` when it is
created. The verifiers in [verify.py](src/text_classification/verify.py) check how objects
fit together. They return a list of problems, and an empty list means valid.

## Not covered yet

- A Field that points to a Class with Fields of its own.
- A unit of measurement on a number. Put it in the Field name, such as `height_m`.
- Relations from an Entity to a Document, or to another Relation.
- Comparing Labels at different levels of the hierarchy.

- Saving and loading schemas and annotations.

## Development

```bash
uv sync
uv run pytest
uv run ruff check
```
