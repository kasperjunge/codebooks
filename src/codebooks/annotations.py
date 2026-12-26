"""Annotations: the codebook applied to one text.

Any choice can be left open in two ways, and both tell the author of the codebook
something:

- nothing_fits: the annotator looked, and the codebook has nothing for it.
- unsure: the annotator looked and could not decide, for the reason given.

A question that is not answered at all means that nobody looked.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from math import isfinite
from typing import Any

from codebooks.codebook import (
    NOTHING_FITS,
    UNSURE,
    Attribute,
    Change,
    Codebook,
    Key,
    RelationType,
)
from codebooks.reading import Fields, suggest


@dataclass(frozen=True)
class Span:
    """A piece of a text. `start` counts from 0, and `end` is one past the last character."""

    start: int
    end: int


LOCATED = "located"
MISSING = "missing"
AMBIGUOUS = "ambiguous"
BAD_OCCURRENCE = "bad_occurrence"


@dataclass(frozen=True)
class Location:
    state: str
    span: Span | None
    places: int


@dataclass(frozen=True)
class NothingFits:
    pass


@dataclass(frozen=True)
class Unsure:
    reason: str


Open = NothingFits | Unsure
Value = str | int | float
Answers = dict[str, tuple[Value, ...] | Open]


@dataclass(frozen=True)
class Mention:
    """One thing, in one place in the text, of exactly one type."""

    id: str
    type: str | Open
    quote: str
    occurrence: int | None
    location: Location
    answers: Answers = field(default_factory=dict)

    @property
    def span(self) -> Span | None:
        return self.location.span if self.location.state == LOCATED else None


@dataclass(frozen=True)
class Relation:
    """One link between two mentions."""

    type: str | Open
    from_id: str
    to_id: str
    answers: Answers = field(default_factory=dict)


@dataclass(frozen=True)
class AnnotationSet:
    """Everything one annotator recorded about one text, under one codebook version.

    `mentions` and `relations` are None when nobody has looked for them.
    """

    text_id: str
    version: int | None
    by: str
    mentions: tuple[Mention, ...] | None
    relations: tuple[Relation, ...] | None
    answers: Answers


def find_quote(text: str, quote: str) -> list[Span]:
    """Every place the quote occurs. A line break in the text matches a space in the quote."""
    words = quote.split()
    if not words:
        return []
    pattern = r"\s+".join(re.escape(word) for word in words)
    # The lookahead also finds places that overlap each other.
    return [Span(m.start(1), m.end(1)) for m in re.finditer(f"(?=({pattern}))", text)]


def locate(text: str, quote: str, occurrence: Any) -> Location:
    """Keep the first match for display, but only accept an unambiguous quote."""
    places = find_quote(text, quote)
    if not places:
        return Location(MISSING, None, 0)
    if occurrence is None:
        return Location(AMBIGUOUS if len(places) > 1 else LOCATED, places[0], len(places))
    if type(occurrence) is not int or not 1 <= occurrence <= len(places):
        return Location(BAD_OCCURRENCE, None, len(places))
    return Location(LOCATED, places[occurrence - 1], len(places))


# Reading annotations


def read_annotations(
    raw: Any,
    text_id: str,
    text: str,
    codebooks: dict[int, Codebook] | None,
    where: str,
    problems: list[str],
) -> AnnotationSet | None:
    """Read the file. With no codebooks, keep unfinished work for display only."""
    top = Fields(raw, where, problems)
    by = top.text("by", required=True)
    version = top.whole_number("codebook_version")
    if codebooks is not None and version is None:
        return None
    if codebooks is not None and version not in codebooks:
        top.problem(
            f"codebook version {version} does not exist. "
            + (f"The latest is {max(codebooks)}" if codebooks else "Run `codebooks save` first")
        )
        return None
    codebook = codebooks[version] if codebooks is not None else None

    mentions = None
    if top.get("mentions") is not None:
        mentions = tuple(_mention(f, text, codebook) for f in _each(top, "mentions"))
        if codebook is not None:
            _check_mentions(mentions, top)
    relations = None
    if top.get("relations") is not None:
        by_id = {m.id: m for m in mentions or ()}
        relations = tuple(_relation(f, by_id, codebook) for f in _each(top, "relations"))
        if codebook is not None:
            _check_repeated(relations, codebook, top)
    answers = _answers(top, codebook.attributes if codebook else None, "a question about the text")
    top.done()
    return AnnotationSet(text_id, version, by, mentions, relations, answers)


def _check_mentions(mentions: tuple[Mention, ...], top: Fields) -> None:
    ids = [m.id for m in mentions if m.id]
    for id in sorted({i for i in ids if ids.count(i) > 1}):
        top.problem(f"mention id {id} is used more than once")
    places = set()
    for mention in mentions:
        place = (mention.span, mention.type)
        if mention.span and isinstance(mention.type, str) and place in places:
            top.problem(f"mention {mention.id} marks the same words as another, as the same type")
        places.add(place)


def _each(fields: Fields, key: str) -> Iterator[Fields]:
    for number, raw in enumerate(fields.list(key), start=1):
        id = raw.get("id") if isinstance(raw, dict) else None
        name = f"{key[:-1]} {id}" if id is not None else f"{key[:-1]} number {number}"
        yield Fields(raw, f"{fields.where} > {name}", fields.problems)


def _id(fields: Fields, key: str) -> str:
    value = fields.get(key, required=True)
    if value is None:
        return ""
    if isinstance(value, bool) or not isinstance(value, (int, str)) or value == "":
        fields.problem(f"`{key}` must be a number or a short text")
        return ""
    return str(value)


def _open(value: Any, fields: Fields, what: str) -> Open | None:
    """NothingFits or Unsure if the value says so, or None if it is an ordinary value."""
    if value == NOTHING_FITS:
        return NothingFits()
    if value == UNSURE or isinstance(value, dict):
        reason = value.get(UNSURE) if isinstance(value, dict) else None
        if isinstance(value, dict) and UNSURE in value and len(value) > 1:
            fields.problem(f"{what}: put the reason in quotes, because a comma ends it")
        if not isinstance(reason, str) or not reason.strip():
            fields.problem(f'{what} must say why it is unsure: {{unsure: "the reason"}}')
            reason = ""
        return Unsure(reason.strip())
    return None


def _type(fields: Fields, known: tuple | None, kind: str) -> str | Open:
    value = fields.get("type", required=True)
    if value is None:
        return ""
    if (open_ := _open(value, fields, "`type`")) is not None:
        return open_
    if known is None:
        return str(value)
    by_id = {t.id: t for t in known}
    if not isinstance(value, str) or value not in by_id:
        active = [t.id for t in known if not t.retired]
        fields.problem(f"`{value}` is not a {kind}. {suggest(str(value), active)}")
        return ""
    if by_id[value].retired:
        fields.problem(f"{kind} `{value}` is retired. {_replacement(by_id[value])}")
    return value


def _replacement(entry) -> str:
    if entry.retired.replaced_by:
        return "Use " + " or ".join(f"`{id}`" for id in entry.retired.replaced_by)
    return "It has no replacement"


def _mention(fields: Fields, text: str, codebook: Codebook | None) -> Mention:
    fields.asked |= {"answers", "occurrence"}
    id = _id(fields, "id")
    type_ = _type(fields, codebook.mention_types if codebook else None, "mention type")
    quote = fields.text("quote", required=True)
    occurrence = fields.whole_number("occurrence") if fields.has("occurrence") else None
    location = locate(text, quote, fields.raw.get("occurrence"))
    if quote and location.state == MISSING:
        fields.problem(f'the text does not contain "{quote}". Copy it exactly')
    elif location.state == AMBIGUOUS:
        fields.problem(
            f'"{quote}" occurs {location.places} times. Add `occurrence: 1` for the first, '
            "and so on, or use a longer quote"
        )
    elif location.state == BAD_OCCURRENCE and occurrence is not None:
        fields.problem(f"`occurrence` must be from 1 to {location.places}")

    known = None
    if codebook:
        known = codebook.mention_attributes(type_) if isinstance(type_, str) else []
    answers = _answers(fields, known, _about(type_)) if type_ or not codebook else {}
    fields.done()
    return Mention(id, type_, quote, occurrence, location, answers)


def _relation(fields: Fields, mentions: dict[str, Mention], codebook: Codebook | None) -> Relation:
    fields.asked.add("answers")
    type_ = _type(fields, codebook.relation_types if codebook else None, "relation type")
    ends = [_id(fields, "from"), _id(fields, "to")]
    if codebook is None:
        return Relation(type_, ends[0], ends[1], _answers(fields, None, ""))
    known = True
    for end in ends:
        if end not in mentions:
            known = False
            if end:
                fields.problem(f"there is no mention {end}")
    if known and ends[0] == ends[1]:
        fields.problem("connects a mention to itself")
        known = False

    relation_type = codebook.relation_type(type_) if isinstance(type_, str) else None
    if known and relation_type:
        _check_ends(fields, relation_type, [mentions[e].type for e in ends], codebook)
    attributes = relation_type.attributes if relation_type else ()
    answers = _answers(fields, attributes, _about(type_)) if type_ else {}
    fields.done()
    return Relation(type_, ends[0], ends[1], answers)


def _about(type_: str | Open) -> str:
    return f"a question about `{type_}`" if type_ and isinstance(type_, str) else "allowed here"


def _check_ends(fields: Fields, relation: RelationType, types: list, codebook: Codebook) -> None:
    def fits(type_: str | Open, allowed: tuple[str, ...]) -> bool:
        # A mention whose type is open, or already reported as wrong, is not held against it.
        if not type_ or not isinstance(type_, str) or codebook.mention_type(type_).retired:
            return True
        return any(t in allowed for t in codebook.type_line(type_))

    first, second = types
    if fits(first, relation.from_types) and fits(second, relation.to_types):
        return
    swapped = fits(second, relation.from_types) and fits(first, relation.to_types)
    if swapped and not relation.directed:
        return
    ends = f"from {' or '.join(relation.from_types)} to {' or '.join(relation.to_types)}"
    fields.problem(
        f"`{relation.id}` goes {ends}, not from {_name(first)} to {_name(second)}"
        + (". Swap `from` and `to`" if swapped else "")
    )


def _name(type_: str | Open) -> str:
    return type_ if isinstance(type_, str) else "a mention without a type"


def _check_repeated(relations: tuple[Relation, ...], codebook: Codebook, top: Fields) -> None:
    seen = set()
    for relation in relations:
        type_ = codebook.relation_type(relation.type) if isinstance(relation.type, str) else None
        if not type_:
            continue
        ends = (relation.from_id, relation.to_id)
        key = (type_.id, ends if type_.directed else frozenset(ends))
        if key in seen:
            top.problem(f"relation `{type_.id}` between {ends[0]} and {ends[1]} is given twice")
        seen.add(key)


def _answers(fields: Fields, attributes, about: str) -> Answers:
    raw = fields.get("answers")
    if raw is None:
        return {}
    inner = Fields(raw, f"{fields.where} > answers", fields.problems)
    if attributes is None:
        return {
            str(id): _answer(value, None, inner)
            for id, value in inner.raw.items()
            if value is not None
        }
    known = {a.id: a for a in attributes}
    answers: Answers = {}
    for id, value in inner.raw.items():
        attribute = known.get(id)
        if attribute is None:
            active = [a.id for a in attributes if not a.retired]
            inner.problem(f"`{id}` is not {about}. {suggest(str(id), active)}")
        elif attribute.retired:
            inner.problem(f"`{id}` is retired. {_replacement(attribute)}")
        elif value is None:
            inner.problem(f"`{id}` is empty. Answer it, or remove it if nobody has looked")
        else:
            answers[id] = _answer(value, attribute, inner)
    return answers


def _answer(value: Any, attribute: Attribute | None, fields: Fields) -> tuple[Value, ...] | Open:
    id = attribute.id if attribute else ""
    if (open_ := _open(value, fields, f"`{id}`")) is not None:
        return open_
    values = value if isinstance(value, list) else [value]
    if attribute is None:
        return tuple(v if isinstance(v, (str, int, float)) else str(v) for v in values)
    good = []
    for one in values:
        if problem := _value_problem(one, attribute):
            fields.problem(f"`{id}`: {problem}")
        elif one in good:
            fields.problem(f"`{id}` has {one} twice")
        else:
            good.append(one)
    if len(good) < len(values):
        return tuple(good)

    if len(values) < attribute.min:
        fields.problem(
            f"`{id}` needs at least {attribute.min}. If the text gives no answer, write "
            f"`{NOTHING_FITS}` or `{{unsure: ...}}`"
        )
    if attribute.max is not None and len(values) > attribute.max:
        fields.problem(f"`{id}` takes at most {attribute.max}, but has {len(values)}")
    if attribute.answer == "categories":
        for one in values:
            for other in attribute.category_line(one)[1:]:
                if other in values:
                    fields.problem(f"`{id}`: `{one}` already means `{other}`. Remove `{other}`")
    return tuple(values)


def _value_problem(value: Any, attribute: Attribute) -> str | None:
    if value in (NOTHING_FITS, UNSURE) or isinstance(value, dict):
        return f"`{NOTHING_FITS}` and `{UNSURE}` cannot be part of a list"
    if attribute.answer == "categories":
        category = attribute.category(value) if isinstance(value, str) else None
        if category is None:
            active = [c.id for c in attribute.categories if not c.retired]
            return f"`{value}` is not one of its categories. {suggest(str(value), active)}"
        if category.retired:
            return f"`{value}` is retired. {_replacement(category)}"
    elif attribute.answer == "number":
        number = isinstance(value, (int, float)) and not isinstance(value, bool)
        if not number or (isinstance(value, float) and not isfinite(value)):
            return f"`{value}` is not a number"
    elif not isinstance(value, str) or not value.strip():
        return f"`{value}` is not text. Put it in quotes"
    return None


# What an annotation set uses, and when it must be read again


def all_answers(
    annotations: AnnotationSet, codebook: Codebook
) -> Iterator[tuple[str, list[Attribute], Answers]]:
    """The text, each mention and each relation: a description, its questions, its answers."""
    yield "the text", list(codebook.attributes), annotations.answers
    for mention in annotations.mentions or ():
        if isinstance(mention.type, str):
            known = codebook.mention_attributes(mention.type)
            yield f'mention {mention.id} "{mention.quote}"', known, mention.answers
    for relation in annotations.relations or ():
        type_ = codebook.relation_type(relation.type) if isinstance(relation.type, str) else None
        if type_:
            about = f"relation {type_.id} from {relation.from_id} to {relation.to_id}"
            yield about, list(type_.attributes), relation.answers


def used(annotations: AnnotationSet, codebook: Codebook) -> set[Key]:
    """The entries it uses. Using a type or category also uses its ancestors."""
    keys: set[Key] = set()
    for mention in annotations.mentions or ():
        if isinstance(mention.type, str):
            keys |= {("mention type", id) for id in codebook.type_line(mention.type)}
    for relation in annotations.relations or ():
        if isinstance(relation.type, str):
            keys.add(("relation type", relation.type))
    for _, attributes, answers in all_answers(annotations, codebook):
        for attribute in attributes:
            if attribute.id not in answers:
                continue
            keys.add(("attribute", attribute.id))
            answer = answers[attribute.id]
            if attribute.answer == "categories" and isinstance(answer, tuple):
                for value in answer:
                    line = attribute.category_line(value)
                    keys |= {("category", id, attribute.id) for id in line}
    return keys


def _left_open(annotations: AnnotationSet, codebook: Codebook) -> set[Key]:
    """Where a choice was left open. A kind alone stands for the choice of type."""
    keys: set[Key] = set()
    if any(not isinstance(m.type, str) for m in annotations.mentions or ()):
        keys.add(("mention type",))
    if any(not isinstance(r.type, str) for r in annotations.relations or ()):
        keys.add(("relation type",))
    for _, _, answers in all_answers(annotations, codebook):
        keys |= {("attribute", id) for id, a in answers.items() if not isinstance(a, tuple)}
    return keys


def _connects_more(change: Change, old: Codebook, new: Codebook) -> bool:
    if change.key[0] != "relation type" or change.action != "changed":
        return False
    before, after = old.relation_type(change.key[1]), new.relation_type(change.key[1])
    # A subtype of a type that was allowed was allowed too.
    return any(
        not set(old.type_line(type_)) & set(allowed)
        for allowed, types in (
            (before.from_types, after.from_types),
            (before.to_types, after.to_types),
        )
        for type_ in types
    )


def needs_rereading(
    change: Change, annotations: AnnotationSet, old: Codebook, new: Codebook
) -> bool:
    """Whether a change to the codebook can make these annotations wrong or incomplete.

    - Something new can be in any text where its kind was looked for, or could not be
      looked for because there was nothing of that kind yet.
    - A relation type that can connect more than before is like something new.
    - A question that moved is new to the texts it now applies to.
    - A new definition affects the texts that use the entry, and those where the choice
      was left open.
    """
    kind = change.key[0]
    if change.action == "reworded":
        return False
    if kind == "purpose":
        return True
    entries = {key: (entry, owner) for key, entry, owner in new.entries()}
    entry, owner = entries.get(change.key, (None, ""))
    uses = used(annotations, old)

    if change.key in uses:
        return True
    new_to_text = change.action in ("added", "restored") or "place" in change.fields
    if new_to_text or _connects_more(change, old, new):
        if entry is None or entry.retired:
            return False
        if kind == "mention type":
            return annotations.mentions is not None or all(t.retired for t in old.mention_types)
        if kind == "relation type":
            return annotations.relations is not None or all(t.retired for t in old.relation_types)
        if kind == "category":
            return ("attribute", change.key[2]) in uses
        if not owner:
            return True
        if new.relation_type(owner):
            return ("relation type", owner) in uses
        return any(
            isinstance(m.type, str) and owner in new.type_line(m.type)
            for m in annotations.mentions or ()
        )

    if change.action == "changed" and entry and not entry.retired:
        choice = ("attribute", change.key[2]) if kind == "category" else (kind,)
        return choice in _left_open(annotations, old)
    return False
