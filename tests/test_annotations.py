"""The rules about annotation files."""

import pytest

from codebooks.annotations import Span, find_quote

NAME = "annotations/r12.yaml"

CASES = {
    "by missing": (lambda d: d.pop("by"), "`by` is missing"),
    "version missing": (lambda d: d.pop("codebook_version"), "`codebook_version` is missing"),
    "unknown version": (lambda d: d.update(codebook_version=2), "The latest is 1"),
    "unknown key": (lambda d: d.update(answer={}), "Did you mean `answers`?"),
    "unknown type": (
        lambda d: d["mentions"][0].update(type="long_barow"),
        "Did you mean `long_barrow`?",
    ),
    "type is a list": (lambda d: d["mentions"][0].update(type=["find"]), "not a mention type"),
    "repeated mention id": (lambda d: d["mentions"][2].update(id=1), "id 1 is used more than once"),
    "quote not in text": (
        lambda d: d["mentions"][1].update(quote="A bronze axe"),
        'does not contain "A bronze axe"',
    ),
    "quote occurs twice": (
        lambda d: d["mentions"][1].update(quote="barrow"),
        "occurs 2 times",
    ),
    "occurrence too high": (
        lambda d: d["mentions"][1].update(quote="barrow", occurrence=3),
        "must be from 1 to 2",
    ),
    "question for another type": (
        lambda d: d["mentions"][1].update(answers={"length_m": 1}),
        "`length_m` is not a question about `find`",
    ),
    "not a number": (
        lambda d: d["mentions"][0]["answers"].update(length_m="42 m"),
        "`42 m` is not a number",
    ),
    "true is not a number": (
        lambda d: d["mentions"][0]["answers"].update(length_m=True),
        "is not a number",
    ),
    "too many answers": (
        lambda d: d["answers"].update(report_kind=["excavation", "survey"]),
        "takes at most 1, but has 2",
    ),
    "too few answers": (lambda d: d["answers"].update(period=[]), "needs at least 1"),
    "same answer twice": (
        lambda d: d["answers"].update(period=["neolithic", "neolithic"]),
        "has neolithic twice",
    ),
    "unknown category": (
        lambda d: d["answers"].update(report_kind="excavations"),
        "Did you mean `excavation`?",
    ),
    "unknown question": (lambda d: d["answers"].update(age=3), "not a question about the text"),
    "empty answer": (lambda d: d["answers"].update(period=None), "`period` is empty"),
    "unsure without reason": (lambda d: d["answers"].update(period="unsure"), "must say why"),
    "unsure with a comma": (
        lambda d: d["answers"].update(period={"unsure": "Neolithic", "or later": None}),
        "put the reason in quotes",
    ),
    "same mention twice": (
        lambda d: d["mentions"].append({"id": 4, "type": "find", "quote": "A flint axe"}),
        "marks the same words as another",
    ),
    "mention id empty": (lambda d: d["mentions"][2].update(id=""), "must be a number or a short"),
    "nothing_fits in a list of numbers": (
        lambda d: d["mentions"][0]["answers"].update(length_m=["nothing_fits"]),
        "cannot be part of a list",
    ),
    "nothing_fits in a list": (
        lambda d: d["answers"].update(period=["nothing_fits"]),
        "cannot be part of a list",
    ),
    "relation to unknown mention": (
        lambda d: d["relations"][0].update(to=9),
        "there is no mention 9",
    ),
    "relation to itself": (lambda d: d["relations"][0].update(to=2), "connects a mention to"),
    "relation the wrong way": (
        lambda d: d["relations"][0].update({"from": 1, "to": 2}),
        "Swap `from` and `to`",
    ),
    "repeated relation": (
        lambda d: d["relations"].append(dict(d["relations"][0])),
        "is given twice",
    ),
}


@pytest.mark.parametrize("case", CASES)
def test_mistake_is_reported(folder, case):
    change, expected = CASES[case]
    folder.edit(NAME, change)
    output = folder.problems()
    assert expected in output
    assert output.startswith("1 problem:")


VALID = {
    "nothing fits": lambda d: d["answers"].update(report_kind="nothing_fits"),
    "nobody looked": lambda d: [d.pop(k) for k in ("mentions", "relations", "answers")],
    "none found": lambda d: d.update(mentions=[], relations=[]),
    "none is allowed": lambda d: d["mentions"][0]["answers"].update(length_m=[]),
    "several answers": lambda d: d["answers"].update(period=["neolithic", "bronze_age"]),
    "occurrence": lambda d: d["mentions"][1].update(quote="barrow", occurrence=2),
    "unsure type": lambda d: d["mentions"][2].update(type={"unsure": "Part of the mound?"}),
    "open type in a relation": lambda d: d["relations"][0].update(to=3),
}


@pytest.mark.parametrize("case", VALID)
def test_valid(folder, case):
    folder.edit(NAME, VALID[case])
    assert folder.problems().startswith("No problems")


def test_an_undirected_relation_can_be_swapped_but_not_repeated(folder):
    folder.edit("codebook.yaml", lambda d: d["relation_types"][0].update(directed=False))
    folder.save()
    swapped = {"type": "found_in", "from": 1, "to": 2}
    folder.edit(NAME, lambda d: d.update(codebook_version=2, relations=[swapped]))
    assert folder.problems().startswith("No problems")
    folder.edit(NAME, lambda d: d["relations"].append({"type": "found_in", "from": 2, "to": 1}))
    assert "is given twice" in folder.problems()


def test_a_category_and_its_parent_cannot_both_be_chosen(folder):
    child = {"id": "late_neolithic", "parent": "neolithic", "definition": "The last part."}
    folder.edit("codebook.yaml", lambda d: d["attributes"][1]["categories"].append(child))
    folder.save()
    answer = {"period": ["neolithic", "late_neolithic"]}
    folder.edit(NAME, lambda d: d.update(codebook_version=2, answers=answer))
    assert "`late_neolithic` already means `neolithic`" in folder.problems()


def test_a_text_answer_must_not_be_blank(folder):
    note = {"id": "site", "definition": "The site's name.", "answer": "text", "min": 0, "max": 1}
    folder.edit("codebook.yaml", lambda d: d["attributes"].append(note))
    folder.save()
    folder.edit(NAME, lambda d: d.update(codebook_version=2, answers={"site": "Nørremark"}))
    assert folder.problems().startswith("No problems")
    folder.edit(NAME, lambda d: d["answers"].update(site=" "))
    assert "is not text" in folder.problems()


def test_dates_and_no_are_text(folder):
    note = {"id": "site", "definition": "The site's name.", "answer": "text", "min": 0, "max": 1}
    folder.edit("codebook.yaml", lambda d: d["attributes"].append(note))
    folder.save()
    for value in ("no", "2020-01-01", "010"):
        folder.write(NAME, f"codebook_version: 2\nby: me\nanswers:\n  site: {value}\n")
        assert folder.problems().startswith("No problems")


def test_an_annotation_needs_its_text(folder):
    folder.write("annotations/r13.yaml", "by: me\ncodebook_version: 1\n")
    assert "there is no texts/r13.txt" in folder.problems()


def test_find_quote():
    assert find_quote("a b\n c", "b c") == [Span(2, 6)]
    assert find_quote("aaa", "aa") == [Span(0, 2), Span(1, 3)]
    assert find_quote("a.b", "a?b") == []
    assert find_quote("text", " ") == []
