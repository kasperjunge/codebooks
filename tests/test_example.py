"""Keep the walkthrough, the skill and the runnable example in sync."""

import re
import shutil
from pathlib import Path

from conftest import Folder, skill_blocks

EXAMPLE = Path(__file__).parents[1] / "examples" / "monuments"


def test_monuments_walkthrough(tmp_path, capsys):
    folder = Folder(shutil.copytree(EXAMPLE, tmp_path / "practice-monuments"), capsys)
    for path, language, reference in [
        ("codebook.yaml", "yaml", "codebook"),
        ("texts/r12.txt", "text", "codebook"),
        ("annotations/r12.yaml", "yaml", "annotations"),
    ]:
        assert (folder.path / path).read_text(encoding="utf-8") == skill_blocks(
            language, reference
        )[0]

    assert folder.section("Texts not annotated") == ["r13"]
    walkthrough = (EXAMPLE / "README.md").read_text(encoding="utf-8")
    (answer,) = re.findall(r"```yaml\n(.*?)```", walkthrough, re.S)
    folder.write("annotations/r13.yaml", answer)
    code, output = folder.run("status")
    assert code == 0, output
    assert "Texts: 2, annotated: 2" in output
    assert "To do" not in output
    assert "Nothing fits (1)" in output and "Unsure (1)" in output
    assert "Stopping signal: 2 new texts" in output
