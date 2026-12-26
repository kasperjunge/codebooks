"""The server behind `codebooks view`: the built page, and the folder as JSON under /api/."""

from __future__ import annotations

import json
import mimetypes
import random
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from codebooks.codebook import Attribute, Codebook, Entry, describe
from codebooks.project import ProjectError, load
from codebooks.status import unused_entries
from codebooks.viewer.corpus import LOCATED, Corpus

APP = Path(__file__).parent / "app"


# The codebook as JSON


def entry_json(entry: Entry) -> dict[str, Any]:
    result: dict[str, Any] = {
        "id": entry.id,
        "name": entry.name if entry.name != entry.id else "",
        "definition": entry.definition,
        "use_when": entry.use_when,
        "not_when": entry.not_when,
        "examples": [{"text": e.text, "quote": e.quote} for e in entry.examples],
        "retired": None,
    }
    if entry.retired:
        result["retired"] = {
            "reason": entry.retired.reason,
            "replaced_by": list(entry.retired.replaced_by),
        }
    return result


def attribute_json(attribute: Attribute) -> dict[str, Any]:
    return entry_json(attribute) | {
        "answer": attribute.answer,
        "min": attribute.min,
        "max": attribute.max,
        "categories": [entry_json(c) | {"parent": c.parent} for c in attribute.categories],
    }


def codebook_json(book: Codebook | None) -> dict[str, Any] | None:
    if book is None:
        return None
    return {
        "purpose": book.purpose,
        "mention_types": [
            entry_json(t)
            | {"parent": t.parent, "attributes": [attribute_json(a) for a in t.attributes]}
            for t in book.mention_types
        ],
        "relation_types": [
            entry_json(t)
            | {
                "from": list(t.from_types),
                "to": list(t.to_types),
                "directed": t.directed,
                "attributes": [attribute_json(a) for a in t.attributes],
            }
            for t in book.relation_types
        ],
        "attributes": [attribute_json(a) for a in book.attributes],
    }


# Counting what is used


def parents(book: Codebook | None) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    """Mention type -> parent, and attribute with categories -> category -> parent."""
    if book is None:
        return {}, {}
    types = {t.id: t.parent for t in book.mention_types}
    attributes = [e for _, e, _ in book.entries() if isinstance(e, Attribute)]
    categories = {
        a.id: {c.id: c.parent for c in a.categories} for a in attributes if a.answer == "categories"
    }
    return types, categories


def line(id: str, up: dict[str, str]) -> list[str]:
    """An entry and its parents, nearest first."""
    result = []
    while id and id not in result:
        result.append(id)
        id = up.get(id, "")
    return result


def _count_answers(target: dict, answers: dict, categories: dict, text_id: str, key: str):
    """Count answers per attribute. Only categories are counted one by one."""
    for attr, ans in answers.items():
        slot = target.setdefault(
            attr, {"cats": {}, "nf": 0, "unsure": 0, "empty": 0, "answered": 0}
        )
        slot["answered"] += 1
        if "v" in ans and not ans["v"]:
            slot["empty"] += 1
        elif ans.get("nf"):
            slot["nf"] += 1
        elif "unsure" in ans:
            slot["unsure"] += 1
        elif attr in categories:
            seen = set()
            for value in ans["v"]:
                if isinstance(value, str):
                    seen |= set(line(value, categories.get(attr, {})))
            for value in seen:
                cat = slot["cats"].setdefault(value, {key: 0, "texts": set()})
                cat[key] += 1
                cat["texts"].add(text_id)


def counts(corpus: Corpus) -> dict[str, Any]:
    """How often each mention type, category and left-open answer is used."""
    type_up, cat_up = parents(corpus.draft)
    text_attrs: dict = {}
    mention_attrs: dict = {}
    types: dict = {}
    for text_id, ann in corpus.annotations.items():
        if "error" in ann:
            continue
        _count_answers(text_attrs, ann["answers"], cat_up, text_id, "n")
        for m in ann["mentions"] or ():
            for t in line(m["type"], type_up) or [m["type"]]:
                slot = types.setdefault(t, {"mentions": 0, "texts": set()})
                slot["mentions"] += 1
                slot["texts"].add(text_id)
            _count_answers(mention_attrs, m["answers"], cat_up, text_id, "mentions")

    def finish(group: dict) -> dict:
        for slot in group.values():
            for cat in slot.get("cats", {}).values():
                cat["texts"] = len(cat["texts"])
            if isinstance(slot.get("texts"), set):
                slot["texts"] = len(slot["texts"])
        return group

    return {
        "text_attributes": finish(text_attrs),
        "mention_attributes": finish(mention_attrs),
        "mention_types": finish(types),
    }


def located(corpus: Corpus) -> dict[str, int]:
    result = {"total": 0, LOCATED: 0, "missing": 0, "ambiguous": 0, "bad_occurrence": 0}
    for ann in corpus.annotations.values():
        for m in ann.get("mentions") or ():
            result["total"] += 1
            result[m["state"]] += 1
    return result


def unlocated(corpus: Corpus) -> list[dict[str, Any]]:
    return [
        {
            "text": id,
            "mention": m["id"],
            "quote": m["quote"],
            "state": m["state"],
            "places": m["places"],
            "occurrence": m["occurrence"],
        }
        for id, ann in sorted(corpus.annotations.items())
        for m in ann.get("mentions") or ()
        if m["state"] != LOCATED
    ]


# What the page asks for


def meta(corpus: Corpus) -> dict[str, Any]:
    bad_files = sum(1 for a in corpus.annotations.values() if a.get("problems") or "error" in a)
    return {
        "folder": str(corpus.folder.resolve()),
        "name": corpus.folder.resolve().name,
        "purpose": corpus.draft.purpose if corpus.draft else "",
        "latest": corpus.latest,
        "versions": [
            {"number": v.number, "saved_at": v.saved_at, "reason": v.reason, "changes": v.changes}
            for v in sorted(corpus.versions.values(), key=lambda v: v.number)
        ],
        "texts": len(corpus.texts),
        "annotated": len(corpus.annotations),
        "located": located(corpus),
        "problems": corpus.problems,
        "files_with_problems": bad_files,
        "checked": corpus.check,
    }


def index(corpus: Corpus) -> dict[str, Any]:
    """One short row per text, with what the filters need, and the counts."""
    rows = []
    for id, text in sorted(corpus.texts.items()):
        ann = corpus.annotations.get(id)
        row: dict[str, Any] = {"id": id, "len": len(text), "snip": snippet(text, 24)}
        if ann is None:
            row["missing"] = True
        elif "error" in ann:
            row["err"] = ann["error"]
        else:
            mentions = ann["mentions"] or []
            row |= {
                "by": ann["by"],
                "v": ann["version"],
                "a": ann["answers"],
                "m": [
                    {"id": m["id"], "t": m["type"], "a": m["answers"], "why": m["type_reason"]}
                    for m in mentions
                ],
                "relations": ann["relations"] or [],
                "looked": ann["mentions"] is not None,
                "bad": sum(1 for m in mentions if m["state"] != LOCATED),
                "pr": len(ann.get("problems") or []),
            }
        rows.append(row)
    return {"texts": rows, "counts": counts(corpus)}


def snippet(text: str, words: int) -> str:
    parts = text.split()
    return " ".join(parts[:words]) + (" …" if len(parts) > words else "")


def text_detail(corpus: Corpus, id: str) -> dict[str, Any] | None:
    if id not in corpus.texts:
        return None
    ann = corpus.annotations.get(id)
    version = None
    if ann and ann.get("version") in corpus.versions:
        v = corpus.versions[ann["version"]]
        version = {"number": v.number, "saved_at": v.saved_at, "reason": v.reason}
    return {
        "id": id,
        "text": corpus.texts[id],
        "annotation": ann,
        "version": version,
        "latest": corpus.latest,
        "path": f"annotations/{id}.yaml",
    }


def _matches(ans: dict | None, value: str, cat_up: dict[str, str]) -> bool:
    if ans is None:
        return value == "unanswered"
    if value == "any":
        return True
    if value == "nothing_fits":
        return bool(ans.get("nf"))
    if value == "unsure":
        return "unsure" in ans
    if value == "answered":
        return "v" in ans and bool(ans["v"])
    if value == "empty":
        return "v" in ans and not ans["v"]
    return any(isinstance(v, str) and value in line(v, cat_up) for v in ans.get("v", []))


_WORD = re.compile(r"\S+")


def kwic(text: str, start: int, end: int, words: int) -> tuple[str, str, str]:
    """The words before a quote, the quote, and the words after, line breaks as spaces."""
    left = _WORD.findall(text[:start])
    right = _WORD.findall(text[end:])
    lpad = text[:start][-1:].isspace() if start else False
    rpad = text[end : end + 1].isspace()
    lefts = " ".join(left[-words:]) + (" " if lpad and left else "")
    rights = (" " if rpad and right else "") + " ".join(right[:words])
    if len(left) > words:
        lefts = "… " + lefts
    if len(right) > words:
        rights += " …"
    return lefts, " ".join(text[start:end].split()), rights


def _int(q: dict[str, str], key: str, default: int, low: int, high: int) -> int:
    try:
        return max(low, min(high, int(q.get(key) or default)))
    except ValueError:
        return default


def mentions(corpus: Corpus, q: dict[str, str]) -> dict[str, Any]:
    """Mentions in context, of one type or with one answer."""
    attr = q.get("attr", "")
    value = q.get("value", "any")
    type_ = q.get("type", "")
    words = _int(q, "ctx", 8, 1, 60)
    limit = _int(q, "limit", 100, 1, 2000)
    offset = _int(q, "offset", 0, 0, 10**9)
    ids = set(q["ids"].split(",")) if q.get("ids") else None
    type_up, all_cat_up = parents(corpus.draft)
    cat_up = all_cat_up.get(attr, {})
    rows = []
    for text_id, ann in sorted(corpus.annotations.items()):
        if "error" in ann or (ids is not None and text_id not in ids):
            continue
        text = corpus.texts[text_id]
        for m in ann["mentions"] or ():
            if type_ and type_ not in (line(m["type"], type_up) or [m["type"]]):
                continue
            if attr and not _matches(m["answers"].get(attr), value, cat_up):
                continue
            row = {
                "text": text_id,
                "mention": m["id"],
                "type": m["type"],
                "type_reason": m["type_reason"],
                "state": m["state"],
                "answers": m["answers"],
            }
            if m["start"] is not None:
                row["left"], row["hit"], row["right"] = kwic(text, m["start"], m["end"], words)
            else:
                row["left"], row["hit"], row["right"] = "", m["quote"], ""
            rows.append(row)
    total = len(rows)
    if q.get("sample") == "1":
        random.Random(q.get("seed") or None).shuffle(rows)
    else:
        sort = q.get("sort", "text")
        if sort == "hit":
            rows.sort(key=lambda r: r.get("hit", "").casefold())
        elif sort == "left":
            rows.sort(key=lambda r: [w.casefold() for w in reversed(r.get("left", "").split())])
        elif sort == "right":
            rows.sort(key=lambda r: r.get("right", "").casefold())
    return {"total": total, "offset": offset, "rows": rows[offset : offset + limit]}


def _squash(text: str) -> str:
    return " ".join(text.split()).casefold()


def search(corpus: Corpus, q: str, scope: str = "all") -> list[str]:
    """Texts that contain the words, line breaks and case ignored."""
    needle = _squash(q)
    if not needle:
        return sorted(corpus.texts)
    found = []
    for id, text in sorted(corpus.texts.items()):
        hay = []
        if scope in ("all", "text"):
            hay.append(text)
        ann = corpus.annotations.get(id)
        if scope in ("all", "annotations") and ann and "error" not in ann:
            hay += [str(ann.get("by", ""))]
            for m in ann["mentions"] or ():
                hay.append(m["quote"])
                hay += _answer_strings(m["answers"])
                if m.get("type_reason"):
                    hay.append(str(m["type_reason"]))
            hay += _answer_strings(ann["answers"])
        if any(needle in _squash(h) for h in hay):
            found.append(id)
    return found


def _answer_strings(answers: dict) -> list[str]:
    out = []
    for ans in answers.values():
        if "unsure" in ans:
            out.append(ans["unsure"])
        for v in ans.get("v", []):
            if isinstance(v, str):
                out.append(v)
    return out


def review(corpus: Corpus) -> dict[str, Any]:
    """Only make claims about unused entries and rechecks when status can run."""
    if not corpus.check:
        return {"unavailable": "Restart without --no-check to check usage and rechecks."}
    try:
        project = load(corpus.folder)
    except ProjectError as error:
        return {"problems": [str(error)]}
    problems = project.problems + project.annotation_problems
    if problems:
        return {"problems": problems}
    return {
        "unused": [{"key": key, "name": describe(key)} for key in unused_entries(project)],
        "recheck": [
            {"id": id, "changes": [str(c) for c in changes]}
            for id, changes in (project.to_recheck() if project.latest else {}).items()
        ],
    }


def api(corpus: Corpus, path: str, q: dict[str, str]) -> Any:
    """The answer to /api/PATH, or None if there is no such thing."""
    if path == "review":
        return review(corpus)
    if path == "meta":
        return meta(corpus)
    if path == "codebook":
        version = int(q["version"]) if q.get("version", "").isdigit() else None
        return codebook_json(corpus.codebook(version))
    if path == "index":
        return index(corpus)
    if path.startswith("text/"):
        return text_detail(corpus, unquote(path[5:]))
    if path == "mentions":
        return mentions(corpus, q)
    if path == "search":
        return {"ids": search(corpus, q.get("q", ""), q.get("scope", "all"))}
    if path == "unlocated":
        return unlocated(corpus)
    return None


# The server


def app_file(path: str) -> Path | None:
    """The built file for a URL path. Anything that is not a file gets the page itself."""
    target = (APP / path.lstrip("/")).resolve()
    if target.is_file() and target.is_relative_to(APP.resolve()):
        return target
    index_html = APP / "index.html"
    return index_html if index_html.is_file() else None


class Handler(BaseHTTPRequestHandler):
    corpus: Corpus

    def log_request(self, code="-", size="-"):  # only failed requests
        if str(getattr(code, "value", code)).startswith(("4", "5")):
            super().log_request(code, size)

    def send(self, status: int, body: bytes, kind: str, cache: str = "no-store") -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    def json(self, data: Any, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
        self.send(status, body, "application/json; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        if not url.path.startswith("/api/"):
            self.static(url.path)
            return
        q = {k: v[-1] for k, v in parse_qs(url.query).items()}
        corpus = self.corpus
        try:
            with corpus.lock:
                corpus.refresh()
                data = api(corpus, url.path[5:], q)
        except Exception as error:  # report it to the page, and in the terminal
            self.json({"error": f"{type(error).__name__}: {error}"}, 500)
            raise
        if data is None:
            self.json({"error": "not found"}, 404)
        else:
            self.json(data)

    def static(self, path: str) -> None:
        file = app_file(unquote(path))
        if file is None:
            self.send(500, b"The viewer is not built. See viewer/README.md.", "text/plain")
            return
        kind = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        if kind.startswith("text/") or kind.endswith(("javascript", "json")):
            kind += "; charset=utf-8"
        # Built assets have a hash in their name, so they can be kept.
        cache = "max-age=31536000, immutable" if file.parent.name == "assets" else "no-store"
        self.send(200, file.read_bytes(), kind, cache)


def serve(folder: Path, host: str, port: int, check: bool = True) -> None:
    """Serve the folder until Ctrl+C."""
    corpus = Corpus(folder, check=check)
    corpus.refresh()
    stats = located(corpus)
    print(
        f"{len(corpus.texts)} texts, {len(corpus.annotations)} annotated, "
        f"{stats['total']} mentions, {stats['total'] - stats[LOCATED]} quotes not located.",
        flush=True,
    )
    handler = type("BoundHandler", (Handler,), {"corpus": corpus})
    server = ThreadingHTTPServer((host, port), handler)
    shown = "127.0.0.1" if host in ("", "0.0.0.0") else host
    print(f"Open http://{shown}:{server.server_port}/  (Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
