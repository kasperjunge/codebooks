"""Keep a read-only project up to date and present its annotation files as JSON."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path

from codebooks.annotations import AnnotationSet, Answers, NothingFits, Unsure
from codebooks.codebook import NOTHING_FITS, UNSURE, Codebook
from codebooks.project import Project, Reader, Version, load


def answers(values: Answers) -> dict:
    result = {}
    for id, answer in values.items():
        if isinstance(answer, NothingFits):
            result[id] = {"nf": True}
        elif isinstance(answer, Unsure):
            result[id] = {"unsure": answer.reason}
        else:
            result[id] = {"v": list(answer)}
    return result


def _details(entry) -> dict:
    kind = entry.type
    if isinstance(kind, Unsure):
        return {"type": UNSURE, "type_reason": kind.reason, "answers": answers(entry.answers)}
    return {
        "type": NOTHING_FITS if isinstance(kind, NothingFits) else kind,
        "type_reason": None,
        "answers": answers(entry.answers),
    }


def annotation_json(found: AnnotationSet) -> dict:
    mentions = []
    for number, mention in enumerate(found.mentions or (), 1):
        location = mention.location
        mentions.append(
            {
                **_details(mention),
                "id": mention.id or f"#{number}",
                "quote": mention.quote,
                "occurrence": mention.occurrence,
                "state": location.state,
                "start": location.span.start if location.span else None,
                "end": location.span.end if location.span else None,
                "places": location.places,
            }
        )
    relations = [{**_details(r), "from": r.from_id, "to": r.to_id} for r in found.relations or ()]
    return {
        "version": found.version,
        "by": found.by,
        "mentions": mentions if found.mentions is not None else None,
        "relations": relations if found.relations is not None else None,
        "answers": answers(found.answers),
    }


class CachedReader(Reader):
    """Reuse a file only while both the file and its inputs are unchanged."""

    def __init__(self):
        self.cache = {}
        self.seen = set()

    def read(self, path, parse, *args):
        self.seen.add(path)
        try:
            stat = path.stat()
        except OSError:
            self.cache.pop(path, None)
            return super().read(path, parse, *args)
        stamp = stat.st_mtime_ns, stat.st_size, stat.st_ino, args
        hit = self.cache.get(path)
        if hit is None or hit[0] != stamp:
            hit = stamp, super().read(path, parse, *args)
            self.cache[path] = hit
        return hit[1]

    def refresh(self, folder, check):
        self.seen.clear()
        project = load(folder, reader=self, check=check, allow_missing_draft=True)
        for path in self.cache.keys() - self.seen:
            del self.cache[path]
        return project


@dataclass
class Corpus:
    folder: Path
    check: bool = True
    lock: threading.Lock = field(default_factory=threading.Lock)
    project: Project = field(init=False)
    annotations: dict[str, dict] = field(default_factory=dict)
    versions: dict[int, Version] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)
    _reader: CachedReader = field(default_factory=CachedReader)

    def refresh(self) -> None:
        project = self._reader.refresh(self.folder, self.check)
        previous = getattr(self, "project", None)
        annotations = {}
        for id, found in project.annotations.items():
            if previous and previous.annotations.get(id) is found:
                annotations[id] = self.annotations[id]
                continue
            data = annotation_json(found)
            if self.check:
                data["problems"] = [
                    p.removeprefix(f"annotations/{id}.yaml: ")
                    for p in project.file_problems.get(id, [])
                ]
            annotations[id] = data
        for id, problems in project.file_problems.items():
            if id not in annotations:
                annotations[id] = {"error": problems[0].removeprefix(f"annotations/{id}.yaml: ")}
        self.project = project
        self.annotations = annotations
        self.versions = {v.number: v for v in project.versions}
        self.problems = project.problems + project.annotation_folder_problems

    @property
    def texts(self) -> dict[str, str]:
        return self.project.texts

    @property
    def draft(self) -> Codebook | None:
        return self.project.draft if isinstance(self.project.draft_raw, dict) else None

    @property
    def latest(self) -> int | None:
        return self.project.latest.number if self.project.latest else None

    def codebook(self, version: int | None = None) -> Codebook | None:
        if version in self.versions:
            return self.versions[version].codebook
        return self.draft
