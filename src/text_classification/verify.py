"""Verifiers for the definition in definition.py.

The classes there reject a single object that is wrong in itself, such as an
empty Span or a missing required Field. The verifiers here check how the objects
fit together. Both return a list of problems, and an empty list means valid.

- verify_schema(schema): is the Annotation Schema consistent?
- verify_annotation(annotation, schema): does an annotation follow it?
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Iterator
from itertools import combinations

from text_classification.definition import (
    AllowedClasses,
    AllowedRelation,
    AnnotationSchema,
    Class,
    DirectedRelation,
    Document,
    Entity,
    Label,
    UndirectedRelation,
    Unit,
)


def verify_schema(schema: AnnotationSchema) -> list[str]:
    """Find problems in a schema.

    - Every Class has a name and a definition, and no two Classes share a name.
    - A Class is on one line only, so it is clear which choice a Label answers.
      A Relation Class may be on several lines if they connect different things.
    - What a Relation connects is allowed on Documents, or on Entities, for both ends.
    """
    problems = []

    by_name = defaultdict(set)
    for cls in _all_classes(schema):
        by_name[cls.name].add(cls)
        if not cls.name.strip():
            problems.append("a Class has no name")
        if not cls.definition.strip():
            problems.append(f"{cls.name} has no definition")
    for name, classes in by_name.items():
        if len(classes) > 1:
            problems.append(f"{len(classes)} different Classes are named {name}")

    for kind, lines in (("documents", schema.documents), ("entities", schema.entities)):
        for one, two in combinations(lines, 2):
            for a, b in _overlaps(one, two):
                problems.append(f"{a.name} and {b.name} overlap on two lines in {kind}")
    for one, two in combinations(schema.relations, 2):
        if _connect_the_same(one, two):
            for a, b in _overlaps(one.allowed, two.allowed):
                problems.append(f"{a.name} and {b.name} overlap on two lines in relations")

    for line in schema.relations:
        ends = (line.source, line.target)
        if not any(
            all(any(allowed.includes(end) for allowed in lines) for end in ends)
            for lines in (schema.documents, schema.entities)
        ):
            problems.append(
                f"{_connects(line)}: both ends must be allowed on Documents, or both on Entities"
            )

    return problems


def verify_annotation(annotation: Iterable[Label], schema: AnnotationSchema) -> list[str]:
    """Find problems in an annotation, given a valid schema.

    - Every Class is allowed on the kind of unit it is given to.
    - A Relation has the right direction and connects what the schema says.
    - A unit gets at most one Class from a binary or multi-class line.
    - A unit does not get a Class that another of its Labels already implies.
    - Documents with the same id have the same text.

    Raises ValueError if the schema itself is not valid.
    """
    schema_problems = verify_schema(schema)
    if schema_problems:
        raise ValueError("the schema is not valid: " + "; ".join(schema_problems))

    labels = set(annotation)
    problems = []

    texts = defaultdict(set)
    classes_of = defaultdict(set)
    for label in labels:
        classes_of[label.unit].add(label.cls)
        for document in _documents(label.unit):
            texts[document.id].add(document.text)
    for id_, versions in texts.items():
        if len(versions) > 1:
            problems.append(f"Document {id_} has {len(versions)} different texts")

    answers = defaultdict(list)
    for label in labels:
        allowed, problem = _find_allowed(label, schema, classes_of)
        if problem:
            problems.append(f"{_describe(label.unit)}: {problem}")
        else:
            answers[label.unit, allowed].append(label.cls)

    for (unit, allowed), classes in answers.items():
        problem = allowed.problem_with(classes)
        if problem:
            problems.append(f"{_describe(unit)}: {problem}")

    return sorted(problems)


def _find_allowed(label: Label, schema: AnnotationSchema, classes_of: dict):
    """The AllowedClasses a Label answers, or the reason there are none."""
    unit, cls = label.unit, label.cls
    if isinstance(unit, (Document, Entity)):
        lines = schema.documents if isinstance(unit, Document) else schema.entities
        for allowed in lines:
            if allowed.includes(cls):
                return allowed, None
        kind = "a Document" if isinstance(unit, Document) else "an Entity"
        return None, f"{cls.name} is not allowed on {kind}"

    with_class = [r for r in schema.relations if r.allowed.includes(cls)]
    if not with_class:
        return None, f"{cls.name} is not allowed on a Relation"

    directed = isinstance(unit, DirectedRelation)
    lines = [r for r in with_class if r.directed == directed]
    if not lines:
        needed = "an UndirectedRelation" if directed else "a DirectedRelation"
        return None, f"{cls.name} needs {needed}"

    if directed:
        orders = [(unit.source, unit.target)]
    else:
        a, b = unit.ends
        orders = [(a, b), (b, a)]
    for line in lines:
        for source, target in orders:
            if _has(classes_of[source], line.source) and _has(classes_of[target], line.target):
                return line.allowed, None
    return None, f"{cls.name} must connect " + " or ".join(_connects(r) for r in lines)


def _all_classes(schema: AnnotationSchema) -> set[Class]:
    """Every Class the schema uses, with ancestors and Field values."""
    todo = [c for line in (*schema.documents, *schema.entities) for c in line.classes]
    for line in schema.relations:
        todo += [line.source, line.target, *line.allowed.classes]
    found = set()
    while todo:
        cls = todo.pop()
        if cls not in found:
            found.add(cls)
            todo += cls.ancestors()
            for field in cls.all_fields():
                if isinstance(field.allowed, AllowedClasses):
                    todo += field.allowed.classes
    return found


def _overlaps(one: AllowedClasses, two: AllowedClasses) -> Iterator[tuple[Class, Class]]:
    return ((a, b) for a in one.classes for b in two.classes if a.overlaps(b))


def _connect_the_same(one: AllowedRelation, two: AllowedRelation) -> bool:
    if one.directed != two.directed:
        return False
    same = one.source.overlaps(two.source) and one.target.overlaps(two.target)
    swapped = one.source.overlaps(two.target) and one.target.overlaps(two.source)
    return same or (not one.directed and swapped)


def _has(classes: set[Class], wanted: Class) -> bool:
    return any(cls.is_a(wanted) for cls in classes)


def _documents(unit: Unit) -> list[Document]:
    if isinstance(unit, Document):
        return [unit]
    if isinstance(unit, Entity):
        return [unit.span.document]
    ends = unit.ends if isinstance(unit, UndirectedRelation) else (unit.source, unit.target)
    return [document for end in ends for document in _documents(end)]


def _connects(line: AllowedRelation) -> str:
    return f"{line.source.name} {'→' if line.directed else '↔'} {line.target.name}"


def _describe(unit: Unit) -> str:
    if isinstance(unit, Document):
        return f"Document {unit.id}"
    if isinstance(unit, Entity):
        span = unit.span
        number = f" #{unit.number}" if unit.number > 1 else ""
        return f"Entity {span.document.id}[{span.start}:{span.end}] {span.text!r}{number}"
    if isinstance(unit, DirectedRelation):
        return f"{_describe(unit.source)} → {_describe(unit.target)}"
    return " ↔ ".join(sorted(_describe(end) for end in unit.ends))
