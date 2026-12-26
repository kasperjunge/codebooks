"""Saving versions, and what a change means for older annotations."""

import pytest

from conftest import Folder

NAME = "annotations/r12.yaml"
RECHECK = "Texts to recheck"
RETIRED = {"reason": "Not needed"}


def new_attribute(id="condition"):
    return {
        "id": id,
        "definition": "How well it is preserved.",
        "answer": "categories",
        "min": 0,
        "max": 1,
        "categories": [{"id": "good", "definition": "Mostly whole."}],
    }


def test_save_numbers_versions_and_records_the_reason(folder):
    folder.edit("codebook.yaml", lambda d: d["mention_types"][0].update(name="Mound"))
    folder.save("Shorter name")
    saved = folder.read("versions/0002.yaml")
    assert saved["version"] == 2
    assert saved["reason"] == "Shorter name"
    assert saved["changes"] == ["reworded mention type `burial_mound` (name)"]
    assert saved["structural"] is False
    assert saved["annotated"] == ["r12"]


def test_save_needs_a_change_a_reason_and_no_problems(folder):
    assert folder.run("save", "--reason", "Again")[0] == 1
    folder.edit("codebook.yaml", lambda d: d["mention_types"][0].update(name="Mound"))
    assert folder.run("save", "--reason", " ")[0] == 1
    folder.edit("codebook.yaml", lambda d: d["mention_types"][0].pop("definition"))
    code, output = folder.run("save", "--reason", "Name")
    assert code == 1 and "`definition` is missing" in output
    assert not (folder.path / "versions/0002.yaml").exists()


def test_mistakes_in_annotations_do_not_stop_a_save(folder):
    # Otherwise a file that already names the coming version could never become valid.
    folder.edit("codebook.yaml", lambda d: d["mention_types"][0].update(name="Mound"))
    folder.edit(NAME, lambda d: d.update(codebook_version=2))
    assert "version 2 does not exist" in folder.problems()
    code, output = folder.run("save", "--reason", "Name")
    assert code == 0 and "mistakes in the annotations" in output
    assert folder.read("versions/0002.yaml")["annotated"] == ["r12"]
    assert not folder.problems()


def test_a_codebook_without_entries_is_not_saved(tmp_path, capsys):
    folder = Folder(tmp_path / "new", capsys)
    folder.run("init", "--purpose", "A purpose")
    code, output = folder.run("save", "--reason", "Start")
    assert code == 1 and "nothing to annotate with" in output


def test_a_file_that_follows_a_newer_version_than_it_says(folder):
    folder.edit("codebook.yaml", AFFECTS["new mention type"])
    folder.save()
    folder.edit(NAME, lambda d: d["mentions"][1].update(type="house"))
    assert "but some of it fits version 2" in folder.problems()


@pytest.mark.parametrize("kind", ["mention", "relation"])
def test_the_first_type_of_a_kind_affects_earlier_texts(tmp_path, capsys, kind):
    folder = Folder(tmp_path / "new", capsys)
    folder.run("init", "--purpose", "A purpose")
    folder.write("texts/a.txt", "A text.")
    first = {"id": "house", "definition": "A building."}
    if kind == "mention":
        folder.edit("codebook.yaml", lambda d: d["attributes"].append(new_attribute()))
        new, where = first, "mention_types"
    else:
        folder.edit("codebook.yaml", lambda d: d["mention_types"].append(first))
        ends = {"from": ["house"], "to": ["house"], "directed": False}
        new, where = {"id": "near", "definition": "x", **ends}, "relation_types"
    folder.save()
    folder.write("annotations/a.yaml", "by: me\ncodebook_version: 1\n")
    folder.edit("codebook.yaml", lambda d: d[where].append(new))
    folder.save()
    assert len(folder.section(RECHECK)) == 1


@pytest.mark.parametrize("place", ["type", "text"])
def test_a_moved_question_affects_the_texts_it_now_applies_to(folder, place):
    folder.edit(NAME, lambda d: d.update(mentions=d["mentions"][1:], relations=[]))

    def move(data):
        moved = data["mention_types"][0]["attributes"].pop()
        target = data if place == "text" else data["mention_types"][2]
        target.setdefault("attributes", []).append(moved)

    folder.edit("codebook.yaml", move)
    folder.save()
    assert len(folder.section(RECHECK)) == 1


def test_a_new_definition_affects_texts_where_a_mention_type_was_left_open(folder):
    open_mention = {"id": 1, "type": "nothing_fits", "quote": "A flint axe"}
    folder.edit(NAME, lambda d: d.update(mentions=[open_mention], relations=[], answers={}))
    folder.edit("codebook.yaml", lambda d: d["mention_types"][2].update(definition="x"))
    folder.save()
    assert len(folder.section(RECHECK)) == 1


def test_a_new_definition_affects_texts_where_a_relation_type_was_left_open(folder):
    folder.edit(NAME, lambda d: d["relations"][0].update(type="nothing_fits"))
    folder.edit("codebook.yaml", lambda d: d["relation_types"][0].update(definition="x"))
    folder.save()
    assert len(folder.section(RECHECK)) == 1


@pytest.mark.parametrize("end", ["from", "to"])
def test_a_relation_that_connects_more_affects_texts_that_do_not_use_it(folder, end):
    folder.edit(NAME, lambda d: d.update(relations=[]))
    relation = {"from": ["find"], "to": ["burial_mound"]}
    relation[end] = ["find", "burial_mound"]
    folder.edit("codebook.yaml", lambda d: d["relation_types"][0].update(relation))
    folder.save()
    assert len(folder.section(RECHECK)) == 1


def test_a_relation_that_connects_less_affects_only_texts_that_use_it(folder):
    folder.edit(NAME, lambda d: d.update(relations=[]))
    folder.edit("codebook.yaml", lambda d: d["relation_types"][0].update(to=["long_barrow"]))
    folder.save()
    assert folder.section(RECHECK) == []


def test_editing_a_retired_entry_affects_nothing_left_open(folder):
    folder.edit("codebook.yaml", lambda d: d["mention_types"][1].update(retired=RETIRED))
    folder.save()
    folder.edit(NAME, lambda d: d.update(codebook_version=2, relations=[]))
    folder.edit(NAME, lambda d: d["mentions"].pop(0))
    folder.edit("codebook.yaml", lambda d: d["mention_types"][1].update(definition="x"))
    folder.save()
    assert folder.section(RECHECK) == []


def test_answers_can_change_from_categories_to_text(folder):
    def change(data):
        data["attributes"][0]["answer"] = "text"
        for category in data["attributes"][0]["categories"]:
            category["retired"] = RETIRED

    folder.edit("codebook.yaml", change)
    assert not folder.problems()


def test_old_annotations_are_checked_against_their_own_version(folder):
    folder.edit("codebook.yaml", lambda d: d["mention_types"][1].update(retired=RETIRED))
    folder.save()
    assert not folder.problems()
    folder.edit(NAME, lambda d: d.update(codebook_version=2))
    assert "`long_barrow` is retired. It has no replacement" in folder.problems()


def test_a_retired_type_names_its_replacement(folder):
    retired = {**RETIRED, "replaced_by": ["burial_mound"]}
    folder.edit("codebook.yaml", lambda d: d["mention_types"][1].update(retired=retired))
    folder.save()
    folder.edit(NAME, lambda d: d.update(codebook_version=2))
    assert "is retired. Use `burial_mound`" in folder.problems()


# The example uses long_barrow, find, found_in, excavation and length_m. One mention has no
# type, and period is unsure.
AFFECTS = {
    "purpose": lambda d: d.update(purpose="Another purpose"),
    "new mention type": lambda d: d["mention_types"].append({"id": "house", "definition": "x"}),
    "new relation type": lambda d: d["relation_types"].append(
        {"id": "near", "definition": "x", "from": ["find"], "to": ["find"], "directed": False}
    ),
    "new question about the text": lambda d: d["attributes"].append(new_attribute()),
    "new question about a used type": lambda d: d["mention_types"][2].update(
        attributes=[new_attribute()]
    ),
    "new question about the parent of a used type": lambda d: d["mention_types"][0][
        "attributes"
    ].append(new_attribute()),
    "new question about a used relation": lambda d: d["relation_types"][0].update(
        attributes=[new_attribute()]
    ),
    "new category of an answered question": lambda d: d["attributes"][0]["categories"].append(
        {"id": "watching", "definition": "x"}
    ),
    "definition of a used type": lambda d: d["mention_types"][1].update(definition="x"),
    "definition of the parent of a used type": lambda d: d["mention_types"][0].update(
        definition="x"
    ),
    "parent of a used type": lambda d: d["mention_types"][1].pop("parent"),
    "definition of a used relation": lambda d: d["relation_types"][0].update(definition="x"),
    "definition of a used category": lambda d: d["attributes"][0]["categories"][0].update(
        definition="x"
    ),
    "definition of a category where the answer was unsure": lambda d: d["attributes"][1][
        "categories"
    ][0].update(definition="x"),
    "number of answers": lambda d: d["attributes"][0].update(max=2),
    "used type retired": lambda d: d["mention_types"][1].update(retired=RETIRED),
}
DOES_NOT_AFFECT = {
    "name": lambda d: d["mention_types"][1].update(name="Long barrow"),
    "examples": lambda d: d["mention_types"][1].pop("examples"),
    "definition of an unused category": lambda d: d["attributes"][0]["categories"][1].update(
        definition="x"
    ),
    "unused category retired": lambda d: d["attributes"][0]["categories"][1].update(
        retired=RETIRED
    ),
}


@pytest.mark.parametrize("case", AFFECTS)
def test_change_that_needs_a_recheck(folder, case):
    folder.edit("codebook.yaml", AFFECTS[case])
    assert folder.section(RECHECK) == []  # not until it is saved
    folder.save()
    assert len(folder.section(RECHECK)) == 1


@pytest.mark.parametrize("case", DOES_NOT_AFFECT)
def test_change_that_needs_no_recheck(folder, case):
    folder.edit("codebook.yaml", DOES_NOT_AFFECT[case])
    folder.save()
    assert folder.section(RECHECK) == []


def test_a_type_that_is_not_used_needs_no_recheck_when_it_changes(folder):
    folder.edit(NAME, lambda d: d.update(mentions=d["mentions"][:1], relations=[]))
    folder.edit("codebook.yaml", lambda d: d["mention_types"][2].update(definition="x"))
    folder.save()
    assert folder.section(RECHECK) == []


def test_rechecking_is_recorded_by_the_version_number(folder):
    folder.edit("codebook.yaml", AFFECTS["purpose"])
    folder.save()
    assert folder.section(RECHECK) == ["r12 (annotated with version 1): changed the purpose"]
    folder.edit(NAME, lambda d: d.update(codebook_version=2))
    assert folder.section(RECHECK) == []


def test_a_change_that_was_undone_needs_no_recheck(folder):
    original = folder.read("codebook.yaml")
    folder.edit("codebook.yaml", AFFECTS["purpose"])
    folder.save()
    folder.write("codebook.yaml", original)
    folder.save()
    assert folder.section(RECHECK) == []


def test_a_retired_entry_can_be_restored(folder):
    folder.edit("codebook.yaml", lambda d: d["mention_types"][1].update(retired=RETIRED))
    folder.save()
    folder.edit("codebook.yaml", lambda d: d["mention_types"][1].pop("retired"))
    folder.save()
    assert folder.read("versions/0003.yaml")["changes"] == ["restored mention type `long_barrow`"]


def test_a_text_that_changes_or_disappears_is_reported(folder):
    folder.write("texts/r12.txt", "The excavation at Nørremark uncovered nothing.")
    assert "texts/r12.txt: has changed since version 1" in folder.problems()
    (folder.path / "texts/r12.txt").unlink()
    assert "texts/r12.txt: is gone" in folder.problems()


def test_a_missing_version_stops_everything(folder):
    folder.edit("codebook.yaml", AFFECTS["purpose"])
    folder.save()
    (folder.path / "versions/0001.yaml").unlink()
    code, output = folder.run("status")
    assert code == 1 and "Restore the missing version" in output


def test_a_damaged_version_stops_everything(folder):
    folder.write("versions/0001.yaml", "version: 1\n")
    code, output = folder.run("status")
    assert code == 1 and "A saved version was changed" in output


def test_explicit_and_omitted_defaults_mean_the_same_thing(folder):
    compact = folder.read("codebook.yaml")
    assert folder.read("versions/0001.yaml")["codebook"] == compact

    def expand(data):
        data["attributes"][0].update(answer="categories", min=1, max=1)
        data["attributes"][1].update(answer="categories", min=1)
        data["mention_types"][0]["attributes"][0].update(max=1)
        data["relation_types"][0].update(directed=True)

    folder.edit("codebook.yaml", expand)
    assert folder.section("Unsaved changes") == []
    code, output = folder.run("save", "--reason", "Spell out defaults")
    assert code == 1 and "Nothing to save" in output

    # Save the explicit form with a real rewording, then shorten it again.
    folder.edit("codebook.yaml", lambda d: d["attributes"][0].update(name="Fieldwork"))
    folder.save("Give the question a name")
    compact["attributes"][0]["name"] = "Fieldwork"
    folder.write("codebook.yaml", compact)
    assert folder.section("Unsaved changes") == []
    assert folder.section(RECHECK) == []
    assert not folder.problems()


def test_explicit_limits_and_undirected_relations_override_defaults(folder):
    def change(data):
        data["relation_types"][0].update(directed=False)
        data["attributes"][0].update(min=0)
        data["relation_types"][0]["attributes"] = [
            {"id": "notes", "definition": "Where the find lay.", "answer": "text"}
        ]

    folder.edit("codebook.yaml", change)
    folder.save("Either order is fine and fieldwork may be absent")

    def annotate(data):
        data["codebook_version"] = 2
        data["answers"]["report_kind"] = []
        data["relations"][0].update({"from": 1, "to": 2, "answers": {"notes": "east"}})

    folder.edit(NAME, annotate)
    assert not folder.problems()
    folder.edit(NAME, lambda d: d["relations"][0]["answers"].update(notes=[]))
    assert "`notes` needs at least 1" in folder.problems()
    folder.edit(NAME, lambda d: d["relations"][0]["answers"].update(notes=["east", "west"]))
    assert "`notes` takes at most 1" in folder.problems()
