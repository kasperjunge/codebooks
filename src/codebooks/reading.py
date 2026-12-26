"""Reading and writing YAML, and collecting every problem instead of stopping at the first."""

from __future__ import annotations

import re
from collections.abc import Iterable
from difflib import get_close_matches
from typing import Any

import yaml


class _Loader(yaml.SafeLoader):
    """YAML without surprises: repeated keys are errors, and `no` and 2020-01-01 are text."""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=True)
            if not isinstance(key, (str, int, float)):
                raise yaml.constructor.ConstructorError(
                    None, None, "a key must be plain text", key_node.start_mark
                )
            if key in seen:
                raise yaml.constructor.ConstructorError(
                    None, None, f"`{key}` is given twice", key_node.start_mark
                )
            seen.add(key)
        return super().construct_mapping(node, deep)


def _construct_text(loader: _Loader, node: yaml.ScalarNode) -> str:
    """Join the two halves that JSON writes an emoji as, or the text can't be printed."""
    value = loader.construct_scalar(node)
    try:
        return value.encode("utf-16", "surrogatepass").decode("utf-16")
    except UnicodeDecodeError:
        raise yaml.constructor.ConstructorError(
            None, None, "has half of a character", node.start_mark
        ) from None


_Loader.add_constructor("tag:yaml.org,2002:str", _construct_text)


class _Dumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


# The loader and the dumper must agree on what is text, or a saved value changes type.
for _class in (_Loader, _Dumper):
    _class.yaml_implicit_resolvers = {}
    for _tag, _pattern, _first in (
        ("bool", r"true|True|TRUE|false|False|FALSE", "tTfF"),
        ("null", r"~|null|Null|NULL|", ["~", "n", "N", ""]),
        ("int", r"[-+]?(0|[1-9][0-9]*)", "-+0123456789"),
        (
            "float",
            r"[-+]?([0-9]+\.[0-9]*|\.[0-9]+)([eE][-+]?[0-9]+)?|[-+]?[0-9]+[eE][-+]?[0-9]+",
            "-+.0123456789",
        ),
    ):
        _class.add_implicit_resolver(
            f"tag:yaml.org,2002:{_tag}", re.compile(rf"^(?:{_pattern})$"), list(_first)
        )


def load_yaml(text: str) -> Any:
    return yaml.load(text, Loader=_Loader)


def dump_yaml(data: Any) -> str:
    return yaml.dump(data, Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=88)


def suggest(word: str, known: Iterable[str]) -> str:
    """A hint for a word that was not found."""
    known = sorted(known)
    close = get_close_matches(word, known, n=1)
    if close:
        return f"Did you mean `{close[0]}`?"
    if known:
        return "Known: " + ", ".join(f"`{k}`" for k in known[:12]) + (", ..." * (len(known) > 12))
    return "None are defined."


_MISSING = object()


class Fields:
    """One mapping from a YAML file. Reads its keys and reports what is wrong with them."""

    def __init__(self, raw: Any, where: str, problems: list[str]):
        self.where = where
        self.problems = problems
        self.asked: set[str] = set()
        self.raw = raw if isinstance(raw, dict) else {}
        self.broken = False
        if not isinstance(raw, dict):
            self.problem("must be a mapping with `key: value` lines")
            self.broken = True

    def problem(self, message: str) -> None:
        # Something that isn't a mapping has that one problem, and not ten missing keys too.
        if not self.broken:
            self.problems.append(f"{self.where}: {message}")

    def defaults(self, **values: Any) -> None:
        """Fill only absent keys. Keep explicit nulls and the original YAML intact."""
        self.raw = values | self.raw

    def has(self, key: str) -> bool:
        return key in self.raw

    def get(self, key: str, required: bool = False) -> Any:
        self.asked.add(key)
        value = self.raw.get(key, _MISSING)
        if value is _MISSING or value is None:
            if required:
                self.problem(f"`{key}` is missing")
            return None
        return value

    def text(self, key: str, required: bool = False) -> str:
        value = self.get(key, required)
        if value is None:
            return ""
        if not isinstance(value, str):
            self.problem(f"`{key}` must be text. Put it in quotes")
            return ""
        if not value.strip():
            self.problem(f"`{key}` is empty")
        return value.strip()

    def whole_number(self, key: str) -> int | None:
        value = self.get(key, required=True)
        if value is None:
            return None
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            self.problem(f"`{key}` must be a whole number, 0 or higher")
            return None
        return value

    def list(self, key: str, required: bool = False) -> list:
        value = self.get(key, required)
        if value is None:
            return []
        if not isinstance(value, list):
            self.problem(f"`{key}` must be a list")
            return []
        return value

    def texts(self, key: str, required: bool = False) -> tuple[str, ...]:
        values = self.list(key, required)
        good = tuple(v for v in values if isinstance(v, str) and v.strip())
        if len(good) != len(values):
            self.problem(f"everything in `{key}` must be text")
        if len(set(good)) != len(good):
            self.problem(f"`{key}` has the same value twice")
        return good

    def done(self) -> None:
        """Report keys that nothing asked for, which are usually spelling mistakes."""
        for key in self.raw:
            if key not in self.asked:
                hint = suggest(str(key), self.asked)
                if self.raw[key] is None:
                    hint = "If it is part of a text with a comma, put that text in quotes"
                self.problem(f"`{key}` is not a known key. {hint}")
