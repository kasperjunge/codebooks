"""The commands, and the whole loop."""

import subprocess
import sys

import pytest

from codebooks.cli import main
from conftest import Folder, skill_blocks

NAME = "annotations/r12.yaml"


def test_init(tmp_path, capsys):
    folder = Folder(tmp_path / "new", capsys)
    assert folder.run("init", "--purpose", "Compare: 100% of them")[0] == 0
    assert folder.read("codebook.yaml")["purpose"] == "Compare: 100% of them"
    assert not folder.problems()
    code, output = folder.run("init", "--purpose", "Again")
    assert code == 1 and "already exists" in output


def test_init_needs_a_purpose(tmp_path, capsys):
    folder = Folder(tmp_path / "new", capsys)
    assert folder.run("init", "--purpose", " ")[0] == 1
    assert not folder.path.exists()
    with pytest.raises(SystemExit):
        main(["init", str(folder.path)])


def test_a_folder_without_a_codebook(tmp_path, capsys):
    code, output = Folder(tmp_path, capsys).run("status")
    assert code == 1 and "There is no codebook.yaml" in output


def test_a_file_that_would_be_skipped_is_reported(folder):
    folder.write("texts/r13.md", "A text")
    folder.write("annotations/r12.yml", "by: me")
    output = folder.problems()
    assert "texts/r13.md: is not a .txt file" in output
    assert "annotations/r12.yml: is not a .yaml file" in output


def test_a_text_that_is_not_utf8_is_reported(folder):
    (folder.path / "texts/r13.txt").write_bytes(b"\xff\xfe\xe5")
    assert "is not UTF-8" in folder.problems()


def test_status_shows_what_needs_attention(folder):
    folder.write("texts/r13.txt", "A survey.")
    folder.edit(NAME, lambda d: d["answers"].pop("report_kind"))
    folder.edit(NAME, lambda d: d["mentions"][0].pop("answers"))
    assert folder.section("Texts not annotated") == ["r13"]
    assert folder.section("Not looked at") == [
        "r12: report_kind for the text",
        'r12: length_m for mention 1 "a long barrow at the northern field edge"',
    ]
    assert folder.section("Nothing fits") == ['r12: type of mention 3 "its eastern end"']
    assert folder.section("Unsure")[0].startswith("r12: period for the text: The pottery")
    unused = folder.section("Not used in any text")
    assert "category `survey` of `report_kind`" in unused
    assert "mention type `burial_mound`" not in unused  # its subtype is used
    assert "mention type `find`: no examples" in folder.section("Without")


def test_status_shows_what_nobody_looked_for(folder):
    folder.edit(NAME, lambda d: [d.pop(k) for k in ("mentions", "relations")])
    looked = folder.section("Not looked at")
    assert [line.split(" (")[0] for line in looked] == ["r12: mentions", "r12: relations"]


def test_status_shows_a_relation_with_an_open_type(folder):
    folder.edit(NAME, lambda d: d["relations"][0].update(type="nothing_fits"))
    assert "r12: type of relation from 2 to 1" in folder.section("Nothing fits")


def test_status_leaves_out_what_was_retired(folder):
    folder.edit(NAME, lambda d: d["answers"].pop("period"))
    folder.edit("codebook.yaml", lambda d: d["attributes"][1].update(retired={"reason": "x"}))
    folder.save()
    assert folder.section("Not looked at") == []
    for title in ("Not used in any text", "Without"):
        assert not any("period" in line for line in folder.section(title))


def test_status_shows_shared_changes_once(folder):
    folder.write("texts/r13.txt", "A survey.")
    folder.write("annotations/r13.yaml", "by: me\ncodebook_version: 1\n")

    def change(data):
        data["purpose"] = "Another"
        data["mention_types"][1]["definition"] = "x"

    folder.edit("codebook.yaml", change)
    folder.save()
    assert folder.section("Changes affecting all") == ["changed the purpose"]
    assert folder.section("Texts to recheck") == [
        "r12 (annotated with version 1): changed mention type `long_barrow` (definition)",
        "r13 (annotated with version 1)",
    ]
    # Entries nobody could have used yet are not called unused.
    folder.edit(
        "codebook.yaml",
        lambda d: d["mention_types"].append({"id": "house", "definition": "A building."}),
    )
    folder.save()
    assert "mention type `house`" not in folder.section("Not used in any text")


@pytest.mark.parametrize(
    "content", ["a: !!int x", "a: !!python/object:x y", "a: " + "[" * 5000, 'a: "\\ud83d"']
)
def test_broken_yaml_never_crashes(folder, content):
    folder.write("annotations/r12.yaml", content)
    assert "is not valid YAML" in folder.problems()


def test_odd_characters(folder):
    folder.edit(NAME, lambda d: d.pop("by"))
    path = folder.path / NAME
    path.write_text(path.read_text(encoding="utf-8") + 'by: "\\ud83d\\ude00"\n', encoding="utf-8")
    assert not folder.problems()
    # å as one character in the text and as two in the quote.
    folder.write("texts/a\u030a.txt", "Vi går hjem.")
    mention = {"id": 1, "type": "find", "quote": "ga\u030ar"}
    data = {"by": "me", "codebook_version": 1, "mentions": [mention]}
    folder.write("annotations/\u00e5.yaml", data)
    assert not folder.problems()


def test_a_text_name_that_ends_with_a_space(folder):
    folder.write("texts/r13 .txt", "A text.")
    assert "has a space at the end" in folder.problems()


def test_status_shortens_long_lists(folder):
    for number in range(30):
        folder.write(f"texts/t{number}.txt", "A text.")
    assert "... and 10 more" in folder.run("status")[1]
    assert len(folder.section("Texts not annotated")) == 30


def test_the_stopping_signal_counts_new_texts(folder):
    def signal():
        return folder.run("status")[1].splitlines()[-1]

    assert "1 new text fully" in signal()
    folder.edit(
        "codebook.yaml",
        lambda d: d["mention_types"].append({"id": "house", "definition": "A building."}),
    )
    assert "will reset this to 0" in signal()
    folder.save()
    assert "0 new texts" in signal()
    # Rechecking an old text is not a new text.
    folder.edit(NAME, lambda d: d.update(codebook_version=2))
    assert "0 new texts" in signal()
    folder.write("texts/r13.txt", "A survey.")
    folder.write("annotations/r13.yaml", "by: me\ncodebook_version: 2\nmentions: []\n")
    assert "0 new texts" in signal()  # the rest has not been looked at
    answers = "{report_kind: survey, period: nothing_fits}"
    folder.edit("annotations/r13.yaml", lambda d: d.update(relations=[]))
    path = folder.path / "annotations/r13.yaml"
    path.write_text(path.read_text() + f"answers: {answers}\n")
    assert "1 new text fully" in signal()
    # A clearer definition does not reset the count.
    folder.edit("codebook.yaml", lambda d: d["mention_types"][0].update(definition="Clearer."))
    folder.save()
    assert "1 new text fully" in signal()


def test_guide_describes_the_latest_saved_version(folder):
    folder.edit("codebook.yaml", lambda d: d.update(purpose="Not saved"))
    guide = (folder.path / "guide.md").read_text(encoding="utf-8")
    assert "Compare prehistoric monuments" in guide and "Not saved" not in guide
    assert "### Burial mound (`burial_mound`)" in guide
    assert "A kind of **Burial mound**. It has the same questions." in guide
    assert "Answer with exactly 1 category." in guide
    assert "Answer with 1 or more categories." in guide
    assert "Goes from `find` to `burial_mound`" in guide
    assert '**Example:** "a long barrow at the northern field edge" (r12)' in guide


def test_guide_lists_what_is_retired(folder):
    # The skill's example of retiring an entry is used here, so that it is checked too.
    from codebooks.reading import load_yaml

    retired = load_yaml(skill_blocks("yaml", "revision")[0])[0]
    folder.edit("codebook.yaml", lambda d: d["mention_types"].__setitem__(1, retired))
    folder.save()
    guide = (folder.path / "guide.md").read_text(encoding="utf-8")
    assert "### `long_barrow`" not in guide
    assert "- mention type `long_barrow`: The reports rarely say" in guide
    assert "Use `burial_mound` instead." in guide


def test_first_skill_example(tmp_path, capsys):
    folder = Folder(tmp_path, capsys)
    folder.run("init", "--purpose", "Compare fieldwork across reports.")
    assert not (tmp_path / "guide.md").exists()
    folder.write("codebook.yaml", skill_blocks("yaml")[0])
    folder.save()
    assert "report_kind" in (tmp_path / "guide.md").read_text()


def test_status_collects_all_problems(folder):
    folder.write("texts/wrong.md", "A survey.")
    folder.write(NAME, "invalid: [")
    code, output = folder.run("status")
    assert code == 1 and "texts/wrong.md" in output and NAME in output


def test_status_summarizes_entries(folder):
    code, output = folder.run("status")
    assert code == 0
    assert "Left open" in output and "its eastern end" in output
    assert "Not used in any text (3)" in output and "Without `not_when` or examples (10)" in output
    assert "--all" in output and "survey" not in output and "no examples" not in output


def test_guide_directory_does_not_leave_a_new_version(folder):
    path = folder.path / "guide.md"
    path.unlink()
    path.mkdir()
    folder.edit("codebook.yaml", lambda d: d.update(purpose="Another"))
    code, output = folder.run("save", "--reason", "New purpose")
    assert code == 1 and "guide.md" in output
    assert not (folder.path / "versions/0002.yaml").exists()


def test_the_installed_command(folder):
    result = subprocess.run(
        [sys.executable, "-m", "codebooks", "status", str(folder.path)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0 and result.stdout.startswith("Purpose:")


def test_the_whole_loop(tmp_path, capsys):
    folder = Folder(tmp_path / "loop", capsys)
    folder.run("init", "--purpose", "See what people write to a library about.")
    folder.write("texts/a.txt", "Can I renew my book?")
    folder.write("texts/b.txt", "The toilet is broken.")
    topic = {
        "id": "topic",
        "definition": "What the message is about.",
        "answer": "categories",
        "min": 1,
        "max": 1,
        "categories": [{"id": "loans", "definition": "Borrowing and returning."}],
    }
    folder.edit("codebook.yaml", lambda d: d["attributes"].append(topic))
    folder.save("First draft")
    head = "by: me\ncodebook_version: "
    folder.write("annotations/a.yaml", head + "1\nanswers: {topic: loans}\n")
    folder.write("annotations/b.yaml", head + "1\nanswers: {topic: nothing_fits}\n")
    assert folder.section("Nothing fits") == ["b: topic for the text"]

    building = {"id": "building", "definition": "Rooms and equipment."}
    folder.edit("codebook.yaml", lambda d: d["attributes"][0]["categories"].append(building))
    folder.save("Text b is about the building, and nothing covered that")
    assert len(folder.section("Texts to recheck")) == 2
    folder.write("annotations/a.yaml", head + "2\nanswers: {topic: loans}\n")
    folder.write("annotations/b.yaml", head + "2\nanswers: {topic: building}\n")
    assert folder.section("Texts to recheck") == []
    assert folder.section("Nothing fits") == []
    assert "Codebook version 2" in (folder.path / "guide.md").read_text()


@pytest.mark.parametrize("command", ["check", "guide"])
def test_removed_commands(command):
    with pytest.raises(SystemExit) as result:
        main([command])
    assert result.value.code == 2


def test_failed_save_preserves_the_guide(folder):
    path = folder.path / "guide.md"
    original = path.read_bytes()
    folder.edit("codebook.yaml", lambda d: d.update(purpose="Another"))
    assert folder.run("save", "--reason", " ")[0] == 1
    assert path.read_bytes() == original


def test_guide_replacement_failure_reports_saved_version(folder, monkeypatch):
    path = folder.path / "guide.md"
    original = path.read_bytes()
    folder.edit("codebook.yaml", lambda d: d.update(purpose="Another"))

    def fail_replace(self, target):
        raise PermissionError("Access denied")

    monkeypatch.setattr(type(path), "replace", fail_replace)
    code, output = folder.run("save", "--reason", "New purpose")
    assert code == 1 and "Version 2 was saved" in output and "guide.md" in output
    assert (folder.path / "versions/0002.yaml").exists()
    assert path.read_bytes() == original
