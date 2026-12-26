"""What needs attention: work left to do, and signs that the codebook should change."""

from __future__ import annotations

from collections import Counter

from codebooks.annotations import AnnotationSet, NothingFits, Unsure, all_answers, used
from codebooks.codebook import Codebook, Key, describe
from codebooks.project import Project

LIMIT = 20


def status(project: Project, show_all: bool = False) -> str:
    lines = [f"Purpose: {' '.join(project.draft.purpose.split())}"]
    latest = project.latest
    if latest:
        reason = " ".join(latest.reason.split())
        lines.append(f"Latest version: {latest.number} ({latest.saved_at[:10]}: {reason})")
    else:
        lines.append("Latest version: none. Run `codebooks save` before annotating")
    lines.append(f"Texts: {len(project.texts)}, annotated: {len(project.annotations)}")

    def group(title: str, sections: list[tuple[str, list[str]]], *, summary=False) -> None:
        if not any(items for _, items in sections):
            return
        lines.extend(["", title])
        for heading, items in sections:
            if not items:
                continue
            lines.append(f"  {heading} ({len(items)})")
            if summary:
                continue
            shown = items if show_all else items[:LIMIT]
            lines.extend(f"    - {item}" for item in shown)
            if len(shown) < len(items):
                lines.append(f"    ... and {len(items) - len(shown)} more. Use --all to see them")

    work = [("Unsaved changes in codebook.yaml", [str(c) for c in project.draft_changes()])]
    if latest:
        recheck = {id: [str(c) for c in found] for id, found in project.to_recheck().items()}
        shared = [
            c for c in next(iter(recheck.values()), []) if all(c in r for r in recheck.values())
        ]
        if len(recheck) < 2:
            shared = []
        work.append(("Changes affecting all texts to recheck", shared))
        items = []
        for id, found in recheck.items():
            own = "; ".join(c for c in found if c not in shared)
            version = project.annotations[id].version
            items.append(f"{id} (annotated with version {version})" + (f": {own}" if own else ""))
        work.append(("Texts to recheck", items))
    work.append(
        ("Texts not annotated", [id for id in project.texts if id not in project.annotations])
    )

    not_looked, nothing, unsure = [], [], []
    for id, found in project.annotations.items():
        codebook = project.codebook_of(found)
        not_looked += [f"{id}: {what}" for what in _not_looked_at(project, found)]
        for what, answer in _left_open(found, codebook):
            if isinstance(answer, Unsure):
                unsure.append(f"{id}: {what}: {answer.reason}")
            else:
                nothing.append(f"{id}: {what}")
    work.append(("Not looked at", not_looked))
    group("To do", work)
    group("Left open", [("Nothing fits", nothing), ("Unsure", unsure)])
    group(
        "Codebook" if show_all else "Codebook (use --all for details)",
        [
            ("Not used in any text", [describe(key) for key in unused_entries(project)]),
            ("Without `not_when` or examples", _thin(project.draft)),
        ],
        summary=not show_all,
    )

    if latest:
        lines += ["", _stopping_signal(project)]
    return "\n".join(lines)


def _not_looked_at(project: Project, annotations: AnnotationSet) -> list[str]:
    """What the annotator's version asked for and the latest one still does."""
    codebook = project.codebook_of(annotations)
    wanted = {key for key, _ in _in_use(codebook)} & {
        key for key, _ in _in_use(project.latest.codebook)
    }
    result = []
    if annotations.mentions is None and any(key[0] == "mention type" for key in wanted):
        result.append("mentions (write `mentions: []` if there are none)")
    if annotations.relations is None and any(key[0] == "relation type" for key in wanted):
        result.append("relations (write `relations: []` if there are none)")
    for what, attributes, answers in all_answers(annotations, codebook):
        missing = [
            a.id for a in attributes if ("attribute", a.id) in wanted and a.id not in answers
        ]
        if missing:
            result.append(f"{', '.join(missing)} for {what}")
    return result


def _left_open(annotations: AnnotationSet, codebook: Codebook):
    """Every choice that was left open, with a description of where."""
    for mention in annotations.mentions or ():
        if not isinstance(mention.type, str):
            yield f'type of mention {mention.id} "{mention.quote}"', mention.type
    for relation in annotations.relations or ():
        if not isinstance(relation.type, str):
            yield f"type of relation from {relation.from_id} to {relation.to_id}", relation.type
    for what, _, answers in all_answers(annotations, codebook):
        for id, answer in answers.items():
            if isinstance(answer, (NothingFits, Unsure)):
                yield f"{id} for {what}", answer


def _in_use(codebook: Codebook):
    """The entries that are not retired, and do not sit on something retired."""
    retired = {key for key, entry, _ in codebook.entries() if entry.retired}
    for key, entry, owner in codebook.entries():
        on_retired = (
            ("mention type", owner) in retired
            or ("relation type", owner) in retired
            or (key[0] == "category" and ("attribute", key[2]) in retired)
        )
        if key not in retired and not on_retired:
            yield key, entry


def unused_entries(project: Project) -> list[Key]:
    """Entries that some annotator could have used, and nobody did."""
    available = {
        key
        for found in project.annotations.values()
        for key, _ in _in_use(project.codebook_of(found))
    }
    counts = Counter(
        key
        for found in project.annotations.values()
        for key in used(found, project.codebook_of(found))
    )
    return [key for key, _ in _in_use(project.draft) if key in available and not counts[key]]


def _thin(codebook: Codebook) -> list[str]:
    result = []
    for key, entry in _in_use(codebook):
        missing = [
            name
            for name, value in (("not_when", entry.not_when), ("examples", entry.examples))
            if not value
        ]
        if missing:
            result.append(f"{describe(key)}: no {' or '.join(missing)}")
    return result


def _stopping_signal(project: Project) -> str:
    last = next((v for v in reversed(project.versions) if v.structural), None)
    if last is None:
        return "Stopping signal: nothing has been added to the codebook yet"
    new = [
        id
        for id, found in project.annotations.items()
        if found.version >= last.number
        and id not in last.annotated
        and not _not_looked_at(project, found)
    ]
    signal = (
        f"Stopping signal: {len(new)} new text{'' if len(new) == 1 else 's'} fully annotated since "
        f"something was last added, retired or restored (version {last.number})"
    )
    if any(c.structural for c in project.draft_changes()):
        signal += ". The unsaved changes will reset this to 0"
    return signal
