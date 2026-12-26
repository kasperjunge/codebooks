import re
from pathlib import Path

import pytest

from codebooks.cli import main
from codebooks.reading import dump_yaml, load_yaml

SKILL = Path(__file__).parents[1] / "skills" / "codebooks-cli" / "SKILL.md"


def skill_blocks(language, name=None):
    path = SKILL.parent / "references" / f"{name}.md" if name else SKILL
    return re.findall(rf"```{language}\n(.*?)```", path.read_text(encoding="utf-8"), re.S)


class Folder:
    """A codebook folder and shortcuts for changing it and running commands."""

    def __init__(self, path, capsys):
        self.path = path
        self.capsys = capsys

    def run(self, command, *options):
        """The exit code and everything printed."""
        self.capsys.readouterr()
        code = main([command, str(self.path), *options])
        captured = self.capsys.readouterr()
        return code, captured.out + captured.err

    def write(self, name, content):
        path = self.path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            content if isinstance(content, str) else dump_yaml(content), encoding="utf-8"
        )

    def read(self, name):
        return load_yaml((self.path / name).read_text(encoding="utf-8"))

    def edit(self, name, change):
        data = self.read(name)
        change(data)
        self.write(name, data)

    def save(self, reason="A reason"):
        code, output = self.run("save", "--reason", reason)
        assert code == 0, output

    def problems(self):
        code, output = self.run("status")
        assert code == (0 if output.startswith("Purpose:") else 1), output
        return output if code else ""

    def section(self, title):
        """The items under a heading in `status`."""
        code, output = self.run("status", "--all")
        assert code == 0, output
        items, inside = [], False
        for line in output.splitlines():
            if line.startswith("    - "):
                items += [line[6:]] if inside else []
            else:
                inside = line.strip().startswith(title)
        return items


@pytest.fixture
def folder(tmp_path, capsys):
    """The example from the skill: one version saved and one text annotated."""
    result = Folder(tmp_path / "monuments", capsys)
    codebook = skill_blocks("yaml", "codebook")[0]
    annotations = skill_blocks("yaml", "annotations")[0]
    result.write("texts/r12.txt", skill_blocks("text", "codebook")[0])
    result.write("codebook.yaml", codebook)
    result.save("First draft")
    result.write("annotations/r12.yaml", annotations)
    return result
