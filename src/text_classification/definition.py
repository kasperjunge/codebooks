"""A definition of text classification, built one concept at a time."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import combinations
from math import isfinite
from typing import Literal, Union


@dataclass(frozen=True)
class Document:
    """A fixed string of characters with a unique identifier.

    - Fixed: Spans point into the text by character position, so the text
      must never change after annotation.
    - The text may be empty. An empty Document has no Spans.
    - Metadata (source, date, language) is not part of a Document.
    """

    id: str
    text: str


@dataclass(frozen=True)
class Span:
    """A contiguous part of one Document, given by start and end character positions.

    - Positions follow Python slicing: `start` is the first character, counted
      from 0, and `end` is one past the last. `document.text[start:end]` is the
      Span's text.
    - A Span is never empty: `start < end`.
    - Spans may overlap and nest. Rules about overlap belong to a specific task.
    - A Span is contiguous. Separate parts are separate Spans.
    """

    document: Document
    start: int
    end: int

    def __post_init__(self):
        if not 0 <= self.start < self.end <= len(self.document.text):
            raise ValueError(
                f"Span needs 0 <= start < end <= {len(self.document.text)}, "
                f"got start={self.start}, end={self.end}"
            )

    @property
    def text(self) -> str:
        return self.document.text[self.start : self.end]


@dataclass(frozen=True)
class Entity:
    """A thing that a Span mentions.

    - The Span says where the thing is mentioned. The Entity is the thing itself,
      and it is what gets a Class and what Relations connect.
    - One Span can mention several things. "Ran aground" is both an event and a
      possible wreck. `number` tells them apart: Entity(span) and Entity(span, 2).
      It has no other meaning.
    """

    span: Span
    number: int = 1

    def __post_init__(self):
        if self.number < 1:
            raise ValueError("an Entity's number starts at 1")


# A Relation is a connection between two ends. It comes in two kinds:
# DirectedRelation, where the order matters ("Anna lives in Aarhus"), and
# UndirectedRelation, where it doesn't ("Anna is married to Peter").
#
# Rules for both kinds:
# - Both ends are Documents, or both ends are Entities in the same Document.
#   An Entity cannot connect to a Document. This may be added later, e.g. for
#   references to other texts.
# - A Relation cannot connect something to itself.
# - A Relation cannot be an end of another Relation. This may be added later,
#   e.g. for "Peter says that Anna lives in Aarhus".


def _check_ends(a: Document | Entity, b: Document | Entity) -> None:
    if not (
        (isinstance(a, Document) and isinstance(b, Document))
        or (isinstance(a, Entity) and isinstance(b, Entity))
    ):
        raise ValueError("both ends must be Documents, or both must be Entities")
    if isinstance(a, Entity) and a.span.document != b.span.document:
        raise ValueError("Entities in a Relation must be in the same Document")
    if a == b:
        raise ValueError("a Relation cannot connect something to itself")


@dataclass(frozen=True)
class DirectedRelation:
    """A Relation from a source to a target, where the order matters."""

    source: Document | Entity
    target: Document | Entity

    def __post_init__(self):
        _check_ends(self.source, self.target)


@dataclass(frozen=True)
class UndirectedRelation:
    """A Relation between two ends, where the order doesn't matter.

    The ends are a set, so UndirectedRelation.between(a, b) equals
    UndirectedRelation.between(b, a).
    """

    ends: frozenset

    def __post_init__(self):
        if len(self.ends) != 2:
            raise ValueError("an UndirectedRelation has two different ends")
        _check_ends(*self.ends)

    @classmethod
    def between(cls, a: Document | Entity, b: Document | Entity) -> UndirectedRelation:
        return cls(frozenset({a, b}))


@dataclass(frozen=True)
class Class:
    """A named value with a definition.

    - The definition tells annotators and models when to use the Class.
    - Classes form a tree: a Class has at most one parent.
    - A Class is also each of its ancestors. An Entity labelled `langhoej` is
      also a `hoej` and an `anlaeg`, without separate Labels for those.
    - Any Class may be used in a Label, also one with children. `anlaeg`
      means "a monument, kind not stated".
    - A Class can have Fields, and it inherits its parent's Fields.
    - Comparing Labels at different levels (`hoej` vs `langhoej`) is not
      defined yet.
    """

    name: str
    definition: str
    parent: Class | None = None
    fields: tuple[Field, ...] = ()

    def __post_init__(self):
        names = [f.name for f in self.all_fields()]
        if len(names) != len(set(names)):
            raise ValueError(f"{self.name} has two Fields with the same name")

    def all_fields(self) -> tuple[Field, ...]:
        """The inherited Fields and its own."""
        inherited = self.parent.all_fields() if self.parent else ()
        return inherited + self.fields

    def ancestors(self) -> list[Class]:
        """The parent, its parent, and so on up to the root."""
        result, node = [], self.parent
        while node is not None:
            result.append(node)
            node = node.parent
        return result

    def is_a(self, other: Class) -> bool:
        return other == self or other in self.ancestors()

    def overlaps(self, other: Class) -> bool:
        """The same Class, or one is an ancestor of the other."""
        return self.is_a(other) or other.is_a(self)


ClassType = Literal["binary", "multi-class", "multi-label"]


@dataclass(frozen=True)
class AllowedClasses:
    """A choice between Classes, and how many of them may be chosen.

    - binary: there is one Class, and it is chosen or not.
    - multi-class: at most one of the Classes.
    - multi-label: as many of the Classes as fit.

    The class type never says that something must be chosen. Only `required` on
    a Field does that.

    `classes` lists the top Classes, and their descendants are included.
    Listing every Class explicitly may be added later.
    """

    class_type: ClassType
    classes: tuple[Class, ...]

    def __post_init__(self):
        if self.class_type not in ("binary", "multi-class", "multi-label"):
            raise ValueError(f"unknown class type: {self.class_type}")
        if not self.classes:
            raise ValueError("at least one Class is needed")
        if self.class_type == "binary" and len(self.classes) != 1:
            raise ValueError("binary has exactly one Class")
        for a, b in combinations(self.classes, 2):
            if a.overlaps(b):
                raise ValueError(f"{a.name} and {b.name} overlap")

    def includes(self, cls: Class) -> bool:
        return any(cls.is_a(top) for top in self.classes)

    def problem_with(self, chosen: Iterable[Class]) -> str | None:
        """Why these Classes cannot be chosen together, or None if they can."""
        chosen = sorted(chosen, key=lambda c: c.name)
        for cls in chosen:
            if not self.includes(cls):
                return f"{cls.name} is not one of the allowed Classes"
        names = ", ".join(c.name for c in chosen)
        if self.class_type != "multi-label" and len(chosen) > 1:
            return f"{self.class_type} allows one Class, got {names}"
        if any(a.overlaps(b) for a, b in combinations(chosen, 2)):
            return f"one Class already implies another in {names}"
        return None


@dataclass(frozen=True)
class Field:
    """A named property that things of a Class can have.

    - `allowed` says what it holds:
        AllowedClasses   Classes, as many as the class type allows
        "number"         one number, such as 1.5
        "text"           one piece of free text, never blank
    - A range is two number Fields, such as `min` and `max`.
    - `required` says whether at least one value must be given. It has no
      default, so it must always be stated.
    - A binary Field cannot be required, because blank already means no.
    - A Class used as a value cannot have Fields of its own.
    """

    name: str
    allowed: AllowedClasses | Literal["number", "text"]
    required: bool

    def __post_init__(self):
        if self.allowed in ("number", "text"):
            return
        if not isinstance(self.allowed, AllowedClasses):
            raise ValueError('a Field holds AllowedClasses, "number" or "text"')
        if self.allowed.class_type == "binary" and self.required:
            raise ValueError("a binary Field cannot be required")
        for cls in self.allowed.classes:
            if cls.all_fields():
                raise ValueError(f"{cls.name} has Fields, so it cannot be a value")

    def problem_with(self, values: list[Value]) -> str | None:
        """Why the Field cannot have these values, or None if it can."""
        if self.required and not values:
            return "a value is required"
        if isinstance(self.allowed, AllowedClasses):
            for value in values:
                if not isinstance(value, Class):
                    return f"{value!r} is not a Class"
                if value.all_fields():
                    return f"{value.name} has Fields, so it cannot be a value"
            return self.allowed.problem_with(values)
        if len(values) > 1:
            return f"only one {self.allowed} is allowed"
        for value in values:
            if self.allowed == "number" and not _is_number(value):
                return f"{value!r} is not a number"
            if self.allowed == "text" and not (isinstance(value, str) and value.strip()):
                return f"{value!r} is not text"
        return None


def _is_number(value: object) -> bool:
    # True and False count as integers in Python, but they are not numbers here.
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)


Value = Union[Class, int, float, str]
Unit = Union[Document, Entity, DirectedRelation, UndirectedRelation]


@dataclass(frozen=True)
class Label:
    """A Class given to one Document, Entity or Relation.

    - An annotation is a set of Labels.
    - A unit with several Classes has several Labels.
    - An Entity or Relation is only annotated once it has a Label.
    - `values` holds the Field values as (Field, value) pairs. A multi-label
      Field with several values has several pairs.
    """

    unit: Unit
    cls: Class
    values: frozenset[tuple[Field, Value]] = frozenset()

    def __post_init__(self):
        if not isinstance(self.unit, (Document, Entity, DirectedRelation, UndirectedRelation)):
            raise ValueError("a Label is given to a Document, Entity or Relation")
        fields = self.cls.all_fields()
        for field, _ in self.values:
            if field not in fields:
                raise ValueError(f"{self.cls.name} has no Field {field.name}")
        for field in fields:
            problem = field.problem_with([v for f, v in self.values if f == field])
            if problem:
                raise ValueError(f"{field.name}: {problem}")


@dataclass(frozen=True)
class AllowedRelation:
    """A Relation the schema allows: what it goes from and to, and its Classes.

    It connects Classes and is written once, before annotating. A
    DirectedRelation or UndirectedRelation connects actual Entities or
    Documents in an annotation.

    `directed` has no default. It must always be stated:
    - True: the order matters, and the annotator makes a DirectedRelation.
    - False: the order doesn't matter, and the annotator makes an
      UndirectedRelation. `source` and `target` can then be swapped.
    """

    source: Class
    target: Class
    directed: bool
    allowed: AllowedClasses


@dataclass(frozen=True)
class AnnotationSchema:
    """The Classes to use in a task: on Documents, on Entities and on Relations.

    Nothing has to be filled in. A Document that fits no Class gets no Label.
    """

    documents: tuple[AllowedClasses, ...] = ()
    entities: tuple[AllowedClasses, ...] = ()
    relations: tuple[AllowedRelation, ...] = ()
