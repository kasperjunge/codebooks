"""The `codebooks` command."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from codebooks import terminal
from codebooks.guide import guide
from codebooks.project import Project, ProjectError, create, load, save
from codebooks.status import status


def main(argv: list[str] | None = None) -> int:
    """Run a command. Returns 0 if all is well, 1 if there is something to fix."""
    arguments = _parser().parse_args(argv)
    try:
        return arguments.run(arguments)
    except ProjectError as error:
        terminal.message(str(error), "!", error=True)
    except OSError as error:
        terminal.message(f"{error.filename or 'File'}: {error.strerror}", "!", error=True)
    return 1


class Parser(argparse.ArgumentParser):
    def __init__(self, **kwargs):
        # Python 3.14 added its own help colors. Apply our palette only once.
        if sys.version_info >= (3, 14):
            kwargs["color"] = False
        super().__init__(**kwargs)

    def format_help(self) -> str:
        return terminal.help_page(super().format_help(), self.prog)


def _parser() -> argparse.ArgumentParser:
    parser = Parser(
        prog="codebooks",
        description="Develop a codebook: what to mark in a set of texts, and how.",
    )
    commands = parser.add_subparsers(required=True, metavar="command")

    def command(name: str, run, help: str) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=help, description=help)
        sub.set_defaults(run=run)
        sub.add_argument(
            "folder", nargs="?", default=".", type=Path, help="the codebook's folder (default: .)"
        )
        return sub

    sub = command("init", _init, "Create a folder for a new codebook.")
    sub.add_argument("--purpose", required=True, help="what the codebook is for")
    command("check", _check, "Find mistakes in the codebook, the texts and the annotations.")
    sub = command("status", _status, "Show what needs attention.")
    sub.add_argument("--all", action="store_true", help="show long lists in full")
    sub = command("save", _save, "Save codebook.yaml as a new version.")
    sub.add_argument("--reason", required=True, help="why the codebook changed")
    command("guide", _guide, "Write the latest version as a readable guide, in guide.md.")
    sub = command("view", _view, "Open a local web page to read the codebook and the annotations.")
    sub.add_argument("--port", type=int, default=8765, help="the port (default: 8765)")
    sub.add_argument(
        "--host", default="127.0.0.1", help="the address to listen on (default: 127.0.0.1)"
    )
    sub.add_argument(
        "--no-check", action="store_true", help="skip checking each annotation file, for speed"
    )
    return parser


def _init(arguments) -> int:
    create(arguments.folder, arguments.purpose)
    terminal.message(f"Created {arguments.folder / 'codebook.yaml'}.")
    print(f"Put the texts in {arguments.folder / 'texts'}, one .txt file each.")
    return 0


def _check(arguments) -> int:
    project = load(arguments.folder)
    if problems := project.problems + project.annotation_problems:
        _show_problems(problems)
        return 1
    terminal.message(
        f"No problems. Texts: {len(project.texts)}, annotated: {len(project.annotations)}."
    )
    return 0


def _status(arguments) -> int:
    project = _load_valid(arguments.folder)
    if project.annotation_problems:
        _show_problems(project.annotation_problems)
        raise ProjectError("Fix the problems first.")
    print(terminal.status_page(status(project, arguments.all)))
    return 0


def _save(arguments) -> int:
    project = _load_valid(arguments.folder)
    version = save(project, arguments.reason)
    terminal.message(f"Saved version {version.number}:")
    for change in version.changes:
        print(f"  - {change}")
    if project.annotation_problems:
        terminal.message(
            "There are mistakes in the annotations. Run `codebooks check` to see them.", "!"
        )
    return 0


def _guide(arguments) -> int:
    project = _load_valid(arguments.folder)
    if not project.versions:
        raise ProjectError("There is no saved version yet. Run `codebooks save` first.")
    path = arguments.folder / "guide.md"
    path.write_text(guide(project.versions), encoding="utf-8", newline="\n")
    terminal.message(f"Wrote {path} from version {project.latest.number}.")
    return 0


def _view(arguments) -> int:
    from codebooks.viewer.server import serve

    if not (arguments.folder / "codebook.yaml").is_file():
        raise ProjectError(f"There is no codebook.yaml in {arguments.folder}.")
    terminal.message(f"Reading {arguments.folder.resolve()} ...", ">", flush=True)
    serve(arguments.folder, arguments.host, arguments.port, check=not arguments.no_check)
    return 0


def _load_valid(folder: Path) -> Project:
    """The project, if the codebook and the texts are in order. Annotations may not be."""
    project = load(folder)
    if project.problems:
        _show_problems(project.problems)
        raise ProjectError("Fix the problems first.")
    return project


def _show_problems(problems: list[str]) -> None:
    count = len(problems)
    terminal.message(f"{count} problem{'s' if count > 1 else ''}:", "!")
    for problem in problems:
        print(f"  - {problem}")


if __name__ == "__main__":
    sys.exit(main())
