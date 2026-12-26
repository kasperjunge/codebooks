"""The codebook: what to mark in a text, and which questions to answer about it.

- A mention type is a kind of thing to mark, such as a person.
- A relation type is a kind of link between two mentions.
- An attribute is a question about a text, a mention or a relation. The answer is
  categories, numbers or text.
- A category is one possible answer to an attribute.

All four are entries: they have an id that never changes, a name, a definition, advice
on when to use them and when not to, and examples quoted from the texts.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from codebooks.reading import Fields, load_yaml, suggest

NOTHING_FITS = "nothing_fits"
UNSURE = "unsure"
UNLIMITED = "unlimited"
RESERVED = (NOTHING_FITS, UNSURE)
ANSWER_KINDS = ("categories", "number", "text")


@dataclass(frozen=True)
class Example:
    text: str
    quote: str


@dataclass(frozen=True)
class Retired:
    """The entry is no longer used. It stays in the file, so old annotations make sense."""

    reason: str
    replaced_by: tuple[str, ...] = ()


@dataclass(frozen=True)
class Entry:
    id: str
    name: str
    definition: str
    use_when: str = ""
    not_when: str = ""
    examples: tuple[Example, ...] = ()
    retired: Retired | None = None


@dataclass(frozen=True)
class Category(Entry):
    """One possible answer. With a parent, choosing it also means the parent."""

    parent: str = ""


@dataclass(frozen=True)
class Attribute(Entry):
    """A question. `min` and `max` say how many answers it takes; max None is unlimited."""

    answer: str = "categories"
    min: int = 1
    max: int | None = 1
    categories: tuple[Category, ...] = ()

    def category(self, id: str) -> Category | None:
        return next((c for c in self.categories if c.id == id), None)

    def category_line(self, id: str) -> list[str]:
        """The category and its ancestors."""
        return _line(id, {c.id: c.parent for c in self.categories})


@dataclass(frozen=True)
class MentionType(Entry):
    """A kind of thing to mark. It is also each of its ancestors and has their attributes."""

    parent: str = ""
    attributes: tuple[Attribute, ...] = ()


@dataclass(frozen=True)
class RelationType(Entry):
    """A kind of link. With directed False, the two ends can be swapped."""

    from_types: tuple[str, ...] = ()
    to_types: tuple[str, ...] = ()
    directed: bool = True
    attributes: tuple[Attribute, ...] = ()


# What identifies an entry: its kind, its id and, for a category, its attribute's id.
Key = tuple[str, ...]


@dataclass(frozen=True)
class Codebook:
    purpose: str
    mention_types: tuple[MentionType, ...] = ()
    relation_types: tuple[RelationType, ...] = ()
    attributes: tuple[Attribute, ...] = ()

    def mention_type(self, id: str) -> MentionType | None:
        return next((t for t in self.mention_types if t.id == id), None)

    def relation_type(self, id: str) -> RelationType | None:
        return next((t for t in self.relation_types if t.id == id), None)

    def type_line(self, id: str) -> list[str]:
        """The mention type and its ancestors."""
        return _line(id, {t.id: t.parent for t in self.mention_types})

    def mention_attributes(self, id: str) -> list[Attribute]:
        """The questions about a mention of this type, inherited ones included."""
        types = [self.mention_type(t) for t in reversed(self.type_line(id))]
        return [a for t in types if t for a in t.attributes]

    def entries(self) -> Iterator[tuple[Key, Entry, str]]:
        """Every entry with its key and the id of the type it sits on, if any."""
        for attribute in self.attributes:
            yield from _attribute_entries(attribute, "")
        for kind, types in (
            ("mention type", self.mention_types),
            ("relation type", self.relation_types),
        ):
            for type_ in types:
                yield (kind, type_.id), type_, ""
                for attribute in type_.attributes:
                    yield from _attribute_entries(attribute, type_.id)


def _attribute_entries(attribute: Attribute, owner: str) -> Iterator[tuple[Key, Entry, str]]:
    yield ("attribute", attribute.id), attribute, owner
    for category in attribute.categories:
        yield ("category", category.id, attribute.id), category, owner


def _line(id: str, parents: dict[str, str]) -> list[str]:
    line = []
    while id and id not in line:
        line.append(id)
        id = parents.get(id, "")
    return line


def describe(key: Key) -> str:
    if key[0] == "purpose":
        return "the purpose"
    if key[0] == "category":
        return f"category `{key[1]}` of `{key[2]}`"
    return f"{key[0]} `{key[1]}`"


# Reading a codebook


def read_codebook(raw: Any, where: str, problems: list[str]) -> Codebook:
    """Build a Codebook from YAML data, and add what is wrong with it to `problems`."""
    top = Fields(raw, where, problems)
    codebook = Codebook(
        purpose=top.text("purpose", required=True),
        mention_types=tuple(_mention_type(f) for f in _each(top, "mention_types")),
        relation_types=tuple(_relation_type(f) for f in _each(top, "relation_types")),
        attributes=tuple(_attribute(f) for f in _each(top, "attributes")),
    )
    top.done()
    _check_together(codebook, where, problems)
    return codebook


def _each(fields: Fields, key: str) -> Iterator[Fields]:
    for number, raw in enumerate(fields.list(key), start=1):
        id = raw.get("id") if isinstance(raw, dict) else None
        name = f"`{id}`" if isinstance(id, str) else f"number {number}"
        yield Fields(raw, f"{fields.where} > {key} > {name}", fields.problems)


def _entry(fields: Fields) -> dict[str, Any]:
    id = fields.text("id", required=True)
    if id and not re.fullmatch(r"[^\W\d]\w*", id):
        fields.problem("`id` must start with a letter and have only letters, digits and `_`")
    elif id and load_yaml(id) != id:
        fields.problem(f"YAML does not read `{id}` as text, so it cannot be an id")
    if id in RESERVED:
        fields.problem(f"`{id}` cannot be an id, because it has a meaning in annotations")

    examples = []
    for example in _each(fields, "examples"):
        examples.append(
            Example(example.text("text", required=True), example.text("quote", required=True))
        )
        example.done()

    retired = None
    if fields.has("retired") and fields.raw["retired"] is None:
        fields.problem("`retired` is empty. Give a reason, or remove the line")
    if fields.get("retired") is not None:
        inner = Fields(fields.raw["retired"], f"{fields.where} > retired", fields.problems)
        retired = Retired(inner.text("reason", required=True), inner.texts("replaced_by"))
        inner.done()

    return {
        "id": id,
        "name": fields.text("name") or id,
        "definition": fields.text("definition", required=True),
        "use_when": fields.text("use_when"),
        "not_when": fields.text("not_when"),
        "examples": tuple(examples),
        "retired": retired,
    }


def _mention_type(fields: Fields) -> MentionType:
    result = MentionType(
        **_entry(fields),
        parent=fields.text("parent"),
        attributes=tuple(_attribute(f) for f in _each(fields, "attributes")),
    )
    fields.done()
    return result


def _relation_type(fields: Fields) -> RelationType:
    fields.defaults(directed=RelationType.directed)
    directed = fields.get("directed", required=True)
    if directed is not None and not isinstance(directed, bool):
        fields.problem("`directed` must be true or false")
    result = RelationType(
        **_entry(fields),
        from_types=fields.texts("from", required=True),
        to_types=fields.texts("to", required=True),
        directed=directed is not False,
        attributes=tuple(_attribute(f) for f in _each(fields, "attributes")),
    )
    for key, types in (("from", result.from_types), ("to", result.to_types)):
        if fields.raw.get(key) == [] and not types:
            fields.problem(f"`{key}` must name at least one mention type")
    fields.done()
    return result


def _attribute(fields: Fields) -> Attribute:
    entry = _entry(fields)
    fields.defaults(min=Attribute.min, max=Attribute.max)
    if fields.has("categories"):
        fields.defaults(answer="categories")
    answer = fields.text("answer", required=True)
    if answer and answer not in ANSWER_KINDS:
        fields.problem("`answer` must be categories, number or text")
    minimum = fields.whole_number("min")
    maximum = None
    if fields.raw.get("max") == UNLIMITED:
        fields.get("max")
    else:
        maximum = fields.whole_number("max")
        if maximum == 0:
            fields.problem(f"`max` must be 1 or higher, or `{UNLIMITED}`")
        elif maximum is not None and minimum is not None and minimum > maximum:
            fields.problem("`min` is higher than `max`")

    categories = []
    for category in _each(fields, "categories"):
        categories.append(Category(**_entry(category), parent=category.text("parent")))
        category.done()
    if answer in ("number", "text") and any(not c.retired for c in categories):
        fields.problem(
            f"has categories, but `answer` is {answer}. Remove them, "
            "or retire those in a saved version"
        )
    if answer == "categories" and not entry["retired"]:
        active = [c for c in categories if not c.retired]
        if not active:
            fields.problem("needs at least one category that is not retired")
        elif minimum is not None and minimum > len(active):
            fields.problem(f"`min` is {minimum}, but there are only {len(active)} categories")
    fields.done()
    return Attribute(
        **entry, answer=answer, min=minimum or 0, max=maximum, categories=tuple(categories)
    )


def _check_together(codebook: Codebook, where: str, problems: list[str]) -> None:
    """The rules about how entries fit together."""

    def problem(key: Key, message: str) -> None:
        problems.append(f"{where}: {describe(key)}: {message}")

    seen: set[Key] = set()
    main_ids: set[str] = set()
    for key, entry, _ in codebook.entries():
        if not entry.id:
            continue
        # Types and attributes share one set of ids. A category's id is its attribute's own.
        repeated = key in seen if key[0] == "category" else entry.id in main_ids
        if repeated:
            hint = ". Two types can share a question if it is on their parent"
            problem(key, "the id is used more than once" + (hint if key[0] == "attribute" else ""))
        seen.add(key)
        if key[0] != "category":
            main_ids.add(entry.id)

    _check_family("mention type", codebook.mention_types, (), problem)
    _check_replacements("mention type", codebook.mention_types, (), problem)
    _check_replacements("relation type", codebook.relation_types, (), problem)
    attributes = [e for _, e, _ in codebook.entries() if isinstance(e, Attribute)]
    _check_replacements("attribute", attributes, (), problem)
    for attribute in attributes:
        _check_family("category", attribute.categories, (attribute.id,), problem)
        _check_replacements("category", attribute.categories, (attribute.id,), problem)

    types = {t.id: t for t in codebook.mention_types if t.id}
    for relation in codebook.relation_types:
        key = ("relation type", relation.id)
        for end in dict.fromkeys(relation.from_types + relation.to_types):
            if end not in types:
                problem(key, f"`{end}` is not a mention type. {suggest(end, types)}")
            elif types[end].retired and not relation.retired:
                problem(key, f"connects `{end}`, which is retired. Use its replacement")


def _check_family(kind: str, family: tuple, rest: Key, problem) -> None:
    by_id = {e.id: e for e in family}
    for entry in family:
        key = (kind, entry.id, *rest)
        if not entry.parent:
            continue
        if entry.parent not in by_id:
            problem(key, f"parent `{entry.parent}` is not a {kind}. {suggest(entry.parent, by_id)}")
            continue
        if by_id[entry.parent].retired and not entry.retired:
            problem(key, f"parent `{entry.parent}` is retired. Choose another parent or none")
        ancestor, steps = entry.parent, 0
        while ancestor in by_id and ancestor != entry.id and steps <= len(by_id):
            ancestor, steps = by_id[ancestor].parent, steps + 1
        if ancestor == entry.id:
            problem(key, "is its own ancestor. Remove one of the parents")


def _check_replacements(kind: str, family, rest: Key, problem) -> None:
    ids = {e.id for e in family}
    for entry in family:
        for id in entry.retired.replaced_by if entry.retired else ():
            if id == entry.id:
                problem((kind, entry.id, *rest), "is replaced by itself")
            elif id not in ids:
                problem(
                    (kind, entry.id, *rest),
                    f"replaced by `{id}`, which is not a {kind}. {suggest(id, ids - {entry.id})}",
                )


# Comparing two versions


@dataclass(frozen=True)
class Change:
    """One difference between two versions of a codebook."""

    key: Key
    action: str  # added, retired, restored, removed, changed, or reworded
    fields: tuple[str, ...] = ()

    @property
    def structural(self) -> bool:
        """Whether the set of entries in use changed, and not only what one says."""
        return self.action in ("added", "retired", "restored")

    def __str__(self) -> str:
        what = f" ({', '.join(self.fields)})" if self.fields else ""
        return f"{self.action} {describe(self.key)}{what}"


def compare(old: Codebook, new: Codebook) -> list[Change]:
    changes = []
    if old.purpose != new.purpose:
        changes.append(Change(("purpose",), "changed"))
    before = {key: (entry, owner) for key, entry, owner in old.entries()}
    after = {key: (entry, owner) for key, entry, owner in new.entries()}
    for key, (entry, owner) in after.items():
        if key not in before:
            changes.append(Change(key, "added"))
            continue
        was, old_owner = before[key]
        if entry.retired and not was.retired:
            changes.append(Change(key, "retired"))
        elif was.retired and not entry.retired:
            changes.append(Change(key, "restored"))
        a, b = _meaning(was, old_owner), _meaning(entry, owner)
        if meaning := tuple(field for field in b if a[field] != b[field]):
            changes.append(Change(key, "changed", meaning))
        wording = tuple(
            field
            for field in ("name", "examples", "retired")
            if getattr(was, field) != getattr(entry, field)
            and not (field == "retired" and bool(was.retired) != bool(entry.retired))
        )
        if wording:
            changes.append(Change(key, "reworded", wording))
    changes += [Change(key, "removed") for key in before if key not in after]
    return changes


def _meaning(entry: Entry, owner: str) -> dict[str, Any]:
    """What decides how an entry is applied. Its name and examples do not."""
    result: dict[str, Any] = {
        "definition": entry.definition,
        "use_when": entry.use_when,
        "not_when": entry.not_when,
        "place": owner,
    }
    if isinstance(entry, (MentionType, Category)):
        result["parent"] = entry.parent
    if isinstance(entry, RelationType):
        result["from"] = frozenset(entry.from_types)
        result["to"] = frozenset(entry.to_types)
        result["directed"] = entry.directed
    if isinstance(entry, Attribute):
        result |= {"answer": entry.answer, "min": entry.min, "max": entry.max}
    return result
