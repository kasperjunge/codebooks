"""The folder with a codebook, its versions, the texts and their annotations."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import yaml

from codebooks.annotations import AnnotationSet, find_quote, needs_rereading, read_annotations
from codebooks.codebook import Change, Codebook, compare, describe, read_codebook
from codebooks.guide import guide
from codebooks.reading import Fields, dump_yaml, load_yaml, suggest


class ProjectError(Exception):
    """Something the user must fix before the command can run."""


@dataclass(frozen=True)
class Version:
    """A saved codebook, with what was true when it was saved."""

    number: int
    saved_at: str
    reason: str
    changes: tuple[str, ...]
    structural: bool
    texts: dict[str, str]  # the fingerprint of each text
    annotated: tuple[str, ...]
    codebook: Codebook


@dataclass
class Project:
    """Everything in the folder, and every problem found while reading it."""

    folder: Path
    draft: Codebook
    draft_raw: Any
    versions: list[Version] = field(default_factory=list)
    texts: dict[str, str] = field(default_factory=dict)
    annotations: dict[str, AnnotationSet] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)
    annotation_folder_problems: list[str] = field(default_factory=list)
    file_problems: dict[str, list[str]] = field(default_factory=dict)

    @property
    def annotation_problems(self) -> list[str]:
        return self.annotation_folder_problems + [
            problem for problems in self.file_problems.values() for problem in problems
        ]

    @property
    def latest(self) -> Version | None:
        return self.versions[-1] if self.versions else None

    def codebook_of(self, annotations: AnnotationSet) -> Codebook:
        return next(v.codebook for v in self.versions if v.number == annotations.version)

    def draft_changes(self) -> list[Change]:
        """What the draft changes since the latest version."""
        return compare(self.latest.codebook if self.latest else Codebook(""), self.draft)

    def to_recheck(self) -> dict[str, list[Change]]:
        """The texts to read again, and the changes that make it necessary."""
        result = {}
        new = self.latest.codebook
        for text_id, found in self.annotations.items():
            if found.version == self.latest.number:
                continue
            old = self.codebook_of(found)
            changes = [c for c in compare(old, new) if needs_rereading(c, found, old, new)]
            if changes:
                result[text_id] = changes
        return result


def create(folder: Path, purpose: str) -> None:
    if not purpose.strip():
        raise ProjectError("The purpose is empty. Say what the codebook is for.")
    if (folder / "codebook.yaml").exists():
        raise ProjectError(f"{folder / 'codebook.yaml'} already exists.")
    for name in ("texts", "annotations", "versions"):
        (folder / name).mkdir(parents=True, exist_ok=True)
    empty: dict[str, Any] = {"purpose": purpose.strip()}
    empty |= {"mention_types": [], "relation_types": [], "attributes": []}
    _write(folder / "codebook.yaml", dump_yaml(empty))


class Reader:
    """Read each file with its own problems. The viewer can reuse unchanged results."""

    def read(self, path: Path, parse, *args):
        problems: list[str] = []
        result = parse(path, *args, problems)
        return result, problems


def _draft(path, problems):
    raw = _read_yaml(path, "codebook.yaml", problems)
    draft = Codebook("") if problems else read_codebook(raw, "codebook.yaml", problems)
    return draft, raw


def load(
    folder: Path,
    *,
    reader: Reader | None = None,
    check: bool = True,
    allow_missing_draft: bool = False,
) -> Project:
    path = folder / "codebook.yaml"
    if not path.is_file() and not allow_missing_draft:
        raise ProjectError(
            f"There is no codebook.yaml in {folder.resolve()}. "
            "Give the right folder, or run `codebooks init`."
        )
    reader = reader or Reader()
    (draft, raw), problems = reader.read(path, _draft)
    project = Project(folder, draft, raw, problems=list(problems))
    _load_versions(project, reader)
    _load_texts(project, reader)
    _load_annotations(project, reader, check)
    _check_draft(project, readable=not problems)
    return project


def save(project: Project, reason: str) -> Version:
    """Save the draft as a new version."""
    if not reason.strip():
        raise ProjectError("The reason is empty. Say why the codebook changed.")
    if not any(project.draft.entries()):
        raise ProjectError("There is nothing to annotate with yet. Add a type or an attribute.")
    changes = project.draft_changes()
    if not changes:
        raise ProjectError("Nothing to save: codebook.yaml is the same as the latest version.")
    number = project.latest.number + 1 if project.latest else 1
    raw = {
        "version": number,
        "saved_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "reason": reason.strip(),
        "changes": [str(c) for c in changes],
        "structural": any(c.structural for c in changes),
        "annotated": _annotated(project),
        "texts": {id: _fingerprint(text) for id, text in project.texts.items()},
        "codebook": project.draft_raw,
    }
    path = project.folder / "versions" / f"{number:04}.yaml"
    path.parent.mkdir(exist_ok=True)
    version = _version(raw, number, path.name, [])
    target = project.folder / "guide.md"
    if target.is_dir():
        raise ProjectError(f"{target} is a directory. Move it before saving.")
    # Prepare the guide before saving, and never leave a partially written guide.
    with TemporaryDirectory(dir=project.folder) as temp:
        staged = Path(temp) / "guide.md"
        _write(staged, guide([*project.versions, version]))
        _write(path, dump_yaml(raw))
        try:
            staged.replace(target)
        except OSError as error:
            raise ProjectError(
                f"Version {number} was saved, but {target} could not be updated: {error}"
            ) from error
    project.versions.append(version)
    return version


def _annotated(project: Project) -> list[str]:
    """The texts with an annotation file, also if the file has mistakes for now."""
    return [id for id in project.texts if (project.folder / "annotations" / f"{id}.yaml").exists()]


def _write(path: Path, content: str) -> None:
    """Write a new file, and never replace one."""
    with path.open("x", encoding="utf-8", newline="\n") as file:
        file.write(content)


def _normal(text: str) -> str:
    """One form for characters like å, which can be written in two ways that look the same."""
    return unicodedata.normalize("NFC", text)


def _fingerprint(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _read_text(path: Path, where: str, problems: list[str]) -> str | None:
    try:
        return _normal(path.read_text(encoding="utf-8-sig"))
    except UnicodeDecodeError:
        problems.append(f"{where}: is not UTF-8 text. Save it as UTF-8")
    except OSError as error:
        problems.append(f"{where}: cannot be read ({error.strerror})")
    return None


def _read_yaml(path: Path, where: str, problems: list[str]) -> Any:
    text = _read_text(path, where, problems)
    if text is None:
        return None
    try:
        return load_yaml(text)
    except yaml.YAMLError as error:
        mark = getattr(error, "problem_mark", None)
        line = f" on line {mark.line + 1}" if mark else ""
        problem = getattr(error, "problem", None) or str(error)
        problems.append(f"{where}: is not valid YAML{line}: {problem}")
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError) as error:
        problems.append(f"{where}: is not valid YAML: {error}")
    return None


def _files(folder: Path, suffix: str, problems: list[str]) -> list[Path]:
    """The files with this suffix. Anything else is reported, so it isn't silently skipped."""
    found = []
    for path in sorted(folder.iterdir()) if folder.is_dir() else []:
        if path.name.startswith("."):
            continue
        if path.is_file() and path.suffix == suffix:
            found.append(path)
        else:
            problems.append(f"{folder.name}/{path.name}: is not a {suffix} file, so it is not used")
    return found


def _read_version(path, number, problems):
    where = f"versions/{path.name}"
    raw = _read_yaml(path, where, problems)
    return None if problems else _version(raw, number, where, problems)


def _load_versions(project: Project, reader: Reader) -> None:
    expected = 1
    for path in _files(project.folder / "versions", ".yaml", project.problems):
        number = int(path.stem) if re.fullmatch(r"\d{4,}", path.stem) else None
        if number != expected:
            project.problems.append(
                f"versions/{path.name}: expected version {expected:04}.yaml here. "
                "Restore the missing version."
            )
            if number is None or number < expected:
                continue
        expected = number + 1
        version, problems = reader.read(path, _read_version, number)
        if problems:
            project.problems.append("A saved version was changed and can't be read. Restore it.")
            project.problems.extend(problems)
        else:
            project.versions.append(version)


def _version(raw: Any, number: int, where: str, problems: list[str]) -> Version:
    top = Fields(raw, where, problems)
    texts = top.get("texts", required=True)
    if not isinstance(texts, dict):
        top.problem("`texts` must be a mapping")
        texts = {}
    return Version(
        number=number,
        saved_at=top.text("saved_at", required=True),
        reason=top.text("reason", required=True),
        changes=top.texts("changes", required=True),
        structural=top.get("structural", required=True) is True,
        texts={str(id): fingerprint for id, fingerprint in texts.items()},
        annotated=tuple(str(id) for id in top.list("annotated", required=True)),
        codebook=read_codebook(top.get("codebook", required=True), where, problems),
    )


def _text(path: Path, problems: list[str]) -> tuple[str | None, str | None]:
    text = _read_text(path, f"texts/{path.name}", problems)
    return text, _fingerprint(text) if text is not None else None


def _load_texts(project: Project, reader: Reader) -> None:
    files = _files(project.folder / "texts", ".txt", project.problems)
    fingerprints = {}
    for path in files:
        (text, fingerprint), problems = reader.read(path, _text)
        project.problems.extend(problems)
        if path.stem != path.stem.strip():
            project.problems.append(
                f"texts/{path.name}: the name has a space at the end. Rename it"
            )
        elif text is not None:
            project.texts[_normal(path.stem)] = text
            fingerprints[_normal(path.stem)] = fingerprint
    names = {_normal(path.stem) for path in files}
    for id, fingerprint in (project.latest.texts if project.latest else {}).items():
        if id not in project.texts:
            if id not in names:
                project.problems.append(f"texts/{id}.txt: is gone. Texts must stay, so restore it")
        elif fingerprints[id] != fingerprint:
            project.problems.append(
                f"texts/{id}.txt: has changed since version {project.latest.number}. "
                "Restore it, and add the new text under another name"
            )


def _load_annotations(project: Project, reader: Reader, check: bool) -> None:
    books = {v.number: v.codebook for v in project.versions} if check else None
    for path in _files(project.folder / "annotations", ".yaml", project.annotation_folder_problems):
        where, id = f"annotations/{path.name}", _normal(path.stem)
        if id not in project.texts:
            project.annotation_folder_problems.append(f"{where}: there is no texts/{id}.txt")
            continue
        annotations, found = reader.read(path, _annotation, id, project.texts[id], books)
        if annotations:
            project.annotations[id] = annotations
        if found:
            project.file_problems[id] = found


def _annotation(path, id, text, books, found):
    where = f"annotations/{path.name}"
    raw = _read_yaml(path, where, found)
    if found:
        return None
    if not isinstance(raw, dict):
        found.append(f"{where}: must be a mapping with `key: value` lines")
        return None
    if books is not None:
        annotations = read_annotations(raw, id, text, books, where, found)
        if not found:
            return annotations
        if annotations and annotations.version < max(books):
            _suggest_version(text, raw, id, books, where, found)
    # Keep unfinished answers visible without treating them as checked.
    return read_annotations(raw, id, text, None, where, [])


def _suggest_version(text: str, raw, id: str, codebooks, where: str, found: list) -> None:
    """Say so if the file seems to follow the latest version, but names an older one."""
    latest = max(codebooks)
    trial: list[str] = []
    renumbered = {**raw, "codebook_version": latest}
    read_annotations(renumbered, id, text, codebooks, where, trial)
    if set(found) - set(trial):
        old = raw["codebook_version"]
        found.insert(
            0,
            f"{where}: says `codebook_version: {old}`, but some of it fits version {latest}. "
            f"If you have rechecked the text, set it to {latest}",
        )


def _check_draft(project: Project, readable: bool) -> None:
    """The rules about the draft that involve the texts or the latest version."""
    for key, entry, _ in project.draft.entries():
        where = f"codebook.yaml: {describe(key)}"
        for example in entry.examples:
            if not example.text or not example.quote:
                continue
            if example.text not in project.texts:
                hint = suggest(example.text, project.texts)
                project.problems.append(f"{where}: example text `{example.text}` not found. {hint}")
            elif not find_quote(project.texts[example.text], example.quote):
                project.problems.append(
                    f'{where}: `{example.text}` does not contain "{example.quote}". Copy it exactly'
                )
    # With other mistakes in the draft, entries can look removed when they are not.
    if project.latest and readable:
        removed = [c for c in project.draft_changes() if c.action == "removed"]
        gone = {c.key for c in removed}
        for change in removed:
            # A removed attribute takes its categories with it. That is one problem.
            if change.key[0] != "category" or ("attribute", change.key[2]) not in gone:
                project.problems.append(
                    f"codebook.yaml: {describe(change.key)} is in version "
                    f"{project.latest.number} but not here. Put it back and add `retired: "
                    "{reason: ..., replaced_by: [...]}`. An id can't be changed; change `name`"
                )
