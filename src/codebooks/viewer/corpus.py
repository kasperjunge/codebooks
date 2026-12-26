"""Read a codebook folder for `codebooks view`, read-only, and keep it in step with the files.

Every request calls `Corpus.refresh()`, which looks at the files' modification times and
reads again only what changed, so annotators can keep writing while the viewer runs.

Quotes are located with `codebooks.annotations.find_quote` and the same occurrence rules
as `codebooks check`, so a highlight is where `check` would put it.
"""

from __future__ import annotations

import threading
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from codebooks.annotations import find_quote, read_annotations
from codebooks.codebook import NOTHING_FITS, UNSURE, Codebook, read_codebook
from codebooks.reading import load_yaml

# A location is one of these.
LOCATED = "located"
MISSING = "missing"  # the text does not contain the quote
AMBIGUOUS = "ambiguous"  # several places and no `occurrence`; shown at the first
BAD_OCCURRENCE = "bad_occurrence"  # `occurrence` is not between 1 and the number of places


def read_text(path: Path) -> str:
    """The same reading as `codebooks`: UTF-8, BOM dropped, one form for characters like å."""
    return unicodedata.normalize("NFC", path.read_text(encoding="utf-8-sig"))


def read_yaml(path: Path) -> Any:
    return load_yaml(read_text(path))


def locate(text: str, quote: Any, occurrence: Any) -> tuple[str, int | None, int | None, int]:
    """Where a mention's quote is: (state, start, end, number of places)."""
    if not isinstance(quote, str) or not quote.strip():
        return MISSING, None, None, 0
    places = find_quote(text, quote.strip())
    if not places:
        return MISSING, None, None, 0
    if occurrence is None:
        if len(places) > 1:
            return AMBIGUOUS, places[0].start, places[0].end, len(places)
        return LOCATED, places[0].start, places[0].end, 1
    if isinstance(occurrence, bool) or not isinstance(occurrence, int):
        return BAD_OCCURRENCE, None, None, len(places)
    if not 1 <= occurrence <= len(places):
        return BAD_OCCURRENCE, None, None, len(places)
    span = places[occurrence - 1]
    return LOCATED, span.start, span.end, len(places)


def answer(value: Any) -> dict[str, Any]:
    """One answer in one shape: {"v": [values]}, {"nf": true} or {"unsure": reason}."""
    if value == NOTHING_FITS:
        return {"nf": True}
    if value == UNSURE:
        return {"unsure": ""}
    if isinstance(value, dict):
        reason = value.get(UNSURE)
        return {"unsure": reason.strip() if isinstance(reason, str) else str(value)}
    values = value if isinstance(value, list) else [value]
    return {"v": [v if isinstance(v, (int, float, str)) else str(v) for v in values]}


def answers(raw: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(raw, dict):
        return {}
    return {str(k): answer(v) for k, v in raw.items() if v is not None}


def mention_type(value: Any) -> str:
    """The type as a string. `nothing_fits` and `unsure` stay as they are."""
    if isinstance(value, dict) and UNSURE in value:
        return UNSURE
    return str(value) if value is not None else ""


def read_annotation(raw: Any, text: str) -> dict[str, Any]:
    """An annotation file as plain data, with each mention located in the text."""
    if not isinstance(raw, dict):
        return {"error": "is not a mapping with `key: value` lines"}
    mentions = []
    raw_mentions = raw.get("mentions")
    for number, m in enumerate(raw_mentions if isinstance(raw_mentions, list) else [], 1):
        if not isinstance(m, dict):
            continue
        state, start, end, places = locate(text, m.get("quote"), m.get("occurrence"))
        type_ = m.get("type")
        mentions.append(
            {
                "id": str(m.get("id", f"#{number}")),
                "type": mention_type(type_),
                "type_reason": type_.get(UNSURE) if isinstance(type_, dict) else None,
                "quote": m.get("quote") if isinstance(m.get("quote"), str) else "",
                "occurrence": m.get("occurrence"),
                "state": state,
                "start": start,
                "end": end,
                "places": places,
                "answers": answers(m.get("answers")),
            }
        )
    relations = []
    raw_relations = raw.get("relations")
    for r in raw_relations if isinstance(raw_relations, list) else []:
        if isinstance(r, dict):
            relations.append(
                {
                    "type": mention_type(r.get("type")),
                    "type_reason": r["type"].get(UNSURE)
                    if isinstance(r.get("type"), dict)
                    else None,
                    "from": str(r.get("from")),
                    "to": str(r.get("to")),
                    "answers": answers(r.get("answers")),
                }
            )
    version = raw.get("codebook_version")
    return {
        "version": version if isinstance(version, int) else None,
        "by": str(raw.get("by", "")),
        "mentions": mentions if raw_mentions is not None else None,
        "relations": relations if raw_relations is not None else None,
        "answers": answers(raw.get("answers")),
    }


@dataclass
class _Cached:
    stamp: tuple
    value: Any


@dataclass
class Version:
    number: int
    saved_at: str
    reason: str
    changes: list[str]
    codebook: Codebook | None
    raw_codebook: Any


@dataclass
class Corpus:
    folder: Path
    check: bool = True  # also collect what `codebooks check` says about each annotation file
    lock: threading.Lock = field(default_factory=threading.Lock)
    texts: dict[str, str] = field(default_factory=dict)
    annotations: dict[str, dict] = field(default_factory=dict)
    versions: dict[int, Version] = field(default_factory=dict)
    draft: Codebook | None = None
    draft_raw: Any = None
    problems: list[str] = field(default_factory=list)
    _cache: dict[str, _Cached] = field(default_factory=dict)

    def _stamp(self, path: Path) -> tuple | None:
        try:
            st = path.stat()
        except OSError:
            return None
        return (st.st_mtime_ns, st.st_size)

    def _cached(self, key: str, path: Path, read, *depends: str):
        """Read a file again only when it, or a file it depends on, changed."""
        stamp = (self._stamp(path), *(self._cache[d].stamp for d in depends if d in self._cache))
        hit = self._cache.get(key)
        if hit is None or hit.stamp != stamp:
            hit = _Cached(stamp, read(path))
            self._cache[key] = hit
        return hit.value

    def _files(self, name: str, suffix: str) -> list[Path]:
        folder = self.folder / name
        if not folder.is_dir():
            return []
        return sorted(
            p for p in folder.iterdir() if p.suffix == suffix and not p.name.startswith(".")
        )

    def refresh(self) -> None:
        problems: list[str] = []
        draft_path = self.folder / "codebook.yaml"
        draft = self._cached("codebook.yaml", draft_path, _safe(read_yaml))
        if isinstance(draft, _Failed):
            problems.append(f"codebook.yaml: {draft.message}")
            self.draft, self.draft_raw = None, None
        else:
            self.draft_raw = draft
            self.draft = self._cached(
                "codebook.yaml#book",
                draft_path,
                lambda _: _quiet_codebook(draft, "codebook.yaml"),
                "codebook.yaml",
            )

        versions = {}
        for path in self._files("versions", ".yaml"):
            raw = self._cached(f"versions/{path.name}", path, _safe(read_yaml))
            if isinstance(raw, _Failed) or not isinstance(raw, dict):
                problems.append(f"versions/{path.name}: cannot be read")
                continue
            number = raw.get("version")
            if not isinstance(number, int) or isinstance(number, bool):
                if not path.stem.isdigit():
                    continue
                number = int(path.stem)
            book = self._cached(
                f"versions/{path.name}#book",
                path,
                lambda _, raw=raw, name=path.name: _quiet_codebook(raw.get("codebook"), name),
            )
            versions[number] = Version(
                number=number,
                saved_at=str(raw.get("saved_at", "")),
                reason=str(raw.get("reason", "")),
                changes=[str(c) for c in raw.get("changes") or []],
                codebook=book,
                raw_codebook=raw.get("codebook"),
            )
        self.versions = versions
        books = {n: v.codebook for n, v in versions.items() if v.codebook}

        texts = {}
        for path in self._files("texts", ".txt"):
            text = self._cached(f"texts/{path.name}", path, _safe(read_text))
            if isinstance(text, _Failed):
                problems.append(f"texts/{path.name}: {text.message}")
            else:
                texts[unicodedata.normalize("NFC", path.stem)] = text
        self.texts = texts

        found_annotations = {}
        for path in self._files("annotations", ".yaml"):
            id = unicodedata.normalize("NFC", path.stem)
            key = f"annotations/{path.name}"
            if id not in texts:
                problems.append(f"{key}: there is no texts/{id}.txt")
                continue
            text_key = f"texts/{id}.txt"
            version_keys = tuple(f"versions/{p.name}" for p in self._files("versions", ".yaml"))

            def read(p: Path, id=id, key=key) -> dict:
                try:
                    raw = read_yaml(p)
                except (OSError, UnicodeDecodeError, yaml.YAMLError, ValueError) as error:
                    return {"error": f"cannot be read: {_short(error)}"}
                result = read_annotation(raw, texts[id])
                if self.check and "error" not in result:
                    found: list[str] = []
                    try:
                        read_annotations(raw, id, texts[id], books, key, found)
                    except Exception as error:  # show it on the page rather than stop
                        found.append(f"{key}: could not be checked ({_short(error)})")
                    result["problems"] = [p.removeprefix(f"{key}: ") for p in found]
                return result

            found_annotations[id] = self._cached(key, path, read, text_key, *version_keys)
        self.annotations = found_annotations

        self.problems = problems

    @property
    def latest(self) -> int | None:
        return max(self.versions) if self.versions else None

    def codebook(self, version: int | None = None) -> Codebook | None:
        if version is not None and version in self.versions:
            return self.versions[version].codebook
        return self.draft


class _Failed:
    def __init__(self, message: str):
        self.message = message


def _short(error: Exception) -> str:
    return str(error).splitlines()[0][:200] if str(error) else type(error).__name__


def _safe(read):
    def wrapped(path: Path):
        try:
            return read(path)
        except (OSError, UnicodeDecodeError, yaml.YAMLError, ValueError) as error:
            return _Failed(f"cannot be read: {_short(error)}")

    return wrapped


def _quiet_codebook(raw: Any, where: str) -> Codebook | None:
    """Read a codebook even if `check` would find mistakes in it."""
    if not isinstance(raw, dict):
        return None
    return read_codebook(raw, where, [])
