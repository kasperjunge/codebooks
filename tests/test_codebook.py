"""The rules about codebook.yaml."""

import pytest


def entry(data, kind, id):
    return next(e for e in data[kind] if e["id"] == id)


# Each case changes the valid example in one way, and names part of the problem.
CASES = {
    "purpose missing": (lambda d: d.pop("purpose"), "`purpose` is missing"),
    "purpose empty": (lambda d: d.update(purpose=" "), "`purpose` is empty"),
    "unknown key": (lambda d: d.update(mention_type=[]), "Did you mean `mention_types`?"),
    "not a list": (lambda d: d.update(attributes={"a": 1}), "`attributes` must be a list"),
    "not a mapping": (lambda d: d["attributes"].append("period"), "must be a mapping"),
    "no definition": (lambda d: d["mention_types"][0].pop("definition"), "`definition` is missing"),
    "id with space": (lambda d: d["mention_types"][2].update(id="a find"), "must start with a"),
    "reserved id": (lambda d: d["mention_types"][2].update(id="unsure"), "cannot be an id"),
    "number as id": (lambda d: d["mention_types"][2].update(id=3), "must be text"),
    "repeated id": (lambda d: d["attributes"][0].update(id="find"), "used more than once"),
    "repeated category": (
        lambda d: d["attributes"][0]["categories"][0].update(id="survey"),
        "category `survey` of `report_kind`: the id is used more than once",
    ),
    "unknown parent": (
        lambda d: d["mention_types"][1].update(parent="burial_mond"),
        "Did you mean `burial_mound`?",
    ),
    "circular parents": (
        lambda d: d["mention_types"][0].update(parent="long_barrow"),
        "its own ancestor",
    ),
    "retired parent": (
        lambda d: d["mention_types"][0].update(retired={"reason": "x"}),
        "parent `burial_mound` is retired",
    ),
    "retired without reason": (
        lambda d: d["mention_types"][1].update(retired={"replaced_by": []}),
        "`reason` is missing",
    ),
    "unknown replacement": (
        lambda d: d["mention_types"][1].update(retired={"reason": "x", "replaced_by": ["mound"]}),
        "replaced by `mound`, which is not a mention type",
    ),
    "replaced by itself": (
        lambda d: d["mention_types"][1].update(
            retired={"reason": "x", "replaced_by": ["long_barrow"]}
        ),
        "replaced by itself",
    ),
    "relation to unknown": (
        lambda d: d["relation_types"][0].update(to=["mound"]),
        "`mound` is not a mention type",
    ),
    "relation to nothing": (lambda d: d["relation_types"][0].update(to=[]), "at least one"),
    "relation to retired": (
        lambda d: d["mention_types"][2].update(retired={"reason": "x"}),
        "connects `find`, which is retired",
    ),
    "example without quote": (
        lambda d: d["mention_types"][1]["examples"][0].pop("quote"),
        "`quote` is missing",
    ),
    "unknown key in an entry": (lambda d: d["attributes"][0].update(note="x"), "`note` is not"),
    "unknown category parent": (
        lambda d: d["attributes"][0]["categories"][0].update(parent="dig"),
        "parent `dig` is not a category",
    ),
    "retired is empty": (
        lambda d: d["mention_types"][1].update(retired=None),
        "`retired` is empty",
    ),
    "id that YAML reads as a value": (
        lambda d: d["attributes"][0]["categories"][0].update(id="true"),
        "YAML does not read `true` as text",
    ),
    "directed null": (
        lambda d: d["relation_types"][0].update(directed=None),
        "`directed` is missing",
    ),
    "directed as text": (
        lambda d: d["relation_types"][0].update(directed="no"),
        "must be true or false",
    ),
    "unknown answer": (lambda d: d["attributes"][0].update(answer="date"), "must be categories"),
    "min null": (lambda d: d["attributes"][0].update(min=None), "`min` is missing"),
    "max null": (lambda d: d["attributes"][0].update(max=None), "`max` is missing"),
    "max zero": (lambda d: d["attributes"][0].update(min=0, max=0), "`max` must be 1 or higher"),
    "min over max": (lambda d: d["attributes"][0].update(min=2), "higher than `max`"),
    "min over categories": (
        lambda d: d["attributes"][1].update(min=3),
        "there are only 2 categories",
    ),
    "no categories": (lambda d: d["attributes"][0].update(categories=[]), "at least one category"),
    "no answer kind": (lambda d: d["attributes"][0].pop("categories"), "`answer` is missing"),
    "null answer": (lambda d: d["attributes"][0].update(answer=None), "`answer` is missing"),
    "explicit categories without list": (
        lambda d: d["attributes"].append({"id": "a", "definition": "A", "answer": "categories"}),
        "at least one category",
    ),
    "number with categories": (
        lambda d: d["attributes"][0].update(answer="number"),
        "has categories, but `answer` is number",
    ),
    "example from unknown text": (
        lambda d: d["mention_types"][1]["examples"][0].update(text="r1"),
        "Did you mean `r12`?",
    ),
    "example not in text": (
        lambda d: d["mention_types"][1]["examples"][0].update(quote="a round barrow"),
        "does not contain",
    ),
    "saved entry removed": (
        lambda d: d["mention_types"][1].update(id="long_mound"),
        "`long_barrow` is in version 1 but not here",
    ),
}


@pytest.mark.parametrize("case", CASES)
def test_mistake_is_reported(folder, case):
    change, expected = CASES[case]
    folder.edit("codebook.yaml", change)
    assert expected in folder.problems()


def test_the_example_is_valid(folder):
    assert not folder.problems()


def test_all_mistakes_are_reported_at_once(folder):
    def change(data):
        data["mention_types"][0].pop("definition")
        data["attributes"][0].update(min=-1)
        data["mention_types"].pop(1)  # not reported while the file has other mistakes

    folder.edit("codebook.yaml", change)
    assert folder.problems().startswith("2 problems")


def test_an_entry_that_is_not_a_mapping_is_one_problem(folder):
    folder.edit("codebook.yaml", lambda d: d["attributes"].append("period"))
    assert folder.problems().startswith("1 problem:")


def test_a_repeated_key_is_an_error(folder):
    folder.write("codebook.yaml", "purpose: One\npurpose: Two\n")
    assert "on line 2: `purpose` is given twice" in folder.problems()


def test_broken_yaml_is_one_problem_with_a_line_number(folder):
    folder.write("codebook.yaml", "purpose: [\n")
    output = folder.problems()
    assert output.startswith("1 problem:") and "not valid YAML on line" in output


def test_an_unsaved_entry_can_be_removed(folder):
    new = {"id": "house", "definition": "A building."}
    folder.edit("codebook.yaml", lambda d: d["mention_types"].append(new))
    assert not folder.problems()
    folder.edit("codebook.yaml", lambda d: d["mention_types"].pop())
    assert not folder.problems()


def test_a_removed_attribute_is_reported_without_its_categories(folder):
    folder.edit("codebook.yaml", lambda d: d["attributes"].pop())
    assert folder.problems().startswith("1 problem:")
