"""Tests for `codebooks view`: reading the folder, and what the server answers."""

import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from codebooks import project
from codebooks.annotations import (
    AMBIGUOUS,
    BAD_OCCURRENCE,
    LOCATED,
    MISSING,
    NothingFits,
    Unsure,
    locate,
)
from codebooks.cli import main
from codebooks.viewer import server
from codebooks.viewer.corpus import Corpus, answers
from codebooks.viewer.server import counts, index, kwic, mentions, search

TEXT = "The barrow was long.\nThe long\nbarrow lay east, by the barrows."

CODEBOOK = """
purpose: Test the viewer.
mention_types:
  - id: thing
    definition: A thing.
    attributes:
      - id: kind
        definition: What kind.
        answer: categories
        min: 1
        max: 1
        categories:
          - id: mound
            definition: A mound.
          - id: long_mound
            parent: mound
            definition: A long mound.
          - id: other
            definition: Something else.
      - id: correction
        definition: The right words.
        answer: text
        min: 0
        max: 1
attributes:
  - id: size
    definition: How big.
    answer: categories
    min: 1
    max: 1
    categories:
      - id: small
        definition: Small.
      - id: big
        definition: Big.
"""

ANNOTATION = """
codebook_version: 1
by: tester
mentions:
  - id: 1
    type: thing
    quote: 'barrow'
    occurrence: 2
    answers:
      kind: long_mound
      correction: 'Barrow'
  - id: 2
    type: thing
    quote: 'The long barrow'
    answers:
      kind: {unsure: 'could be a ship'}
  - id: 3
    type: nothing_fits
    quote: 'east'
  - id: 4
    type: thing
    quote: 'barrows.'
    answers:
      kind: nothing_fits
answers:
  size: {unsure: 'not said'}
"""


@pytest.mark.parametrize(
    "quote, occurrence, expected",
    [
        ("long barrow", None, (LOCATED, 25, 36)),  # a line break matches a space
        ("barrow", None, (AMBIGUOUS, 4, 10)),  # three places, one inside "barrows"
        ("barrow", 3, (LOCATED, 54, 60)),  # occurrence counts matches inside longer words
        ("barrow", 4, (BAD_OCCURRENCE, None, None)),
        ("ship", None, (MISSING, None, None)),
        ("  east, ", None, (LOCATED, 41, 46)),
    ],
)
def test_locate(quote, occurrence, expected):
    location = locate(TEXT, quote, occurrence)
    span = location.span
    assert (location.state, span.start if span else None, span.end if span else None) == expected


def test_answer_shapes():
    assert answers(
        {"a": NothingFits(), "b": Unsure("why"), "c": ("a", "b"), "d": (), "e": (42,)}
    ) == {
        "a": {"nf": True},
        "b": {"unsure": "why"},
        "c": {"v": ["a", "b"]},
        "d": {"v": []},
        "e": {"v": [42]},
    }


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    root = tmp_path / "book"
    project.create(root, "x")
    (root / "codebook.yaml").unlink()
    (root / "codebook.yaml").write_text(CODEBOOK)
    (root / "texts" / "t1.txt").write_text(TEXT)
    (root / "texts" / "t2.txt").write_text("Nothing here.")
    project.save(project.load(root), "first")
    (root / "annotations" / "t1.yaml").write_text(ANNOTATION)
    return root


def test_spans_match_codebooks(folder):
    """Every located mention is where `codebooks` puts it."""
    loaded = project.load(folder)
    assert loaded.annotation_problems == []
    expected = {m.id: (m.span.start, m.span.end) for m in loaded.annotations["t1"].mentions}
    corpus = Corpus(folder)
    corpus.refresh()
    mentions = corpus.annotations["t1"]["mentions"]
    assert {m["id"]: (m["start"], m["end"]) for m in mentions} == expected
    assert corpus.annotations["t1"]["problems"] == []


def test_counts_and_index(folder):
    corpus = Corpus(folder)
    corpus.refresh()
    c = counts(corpus)
    kind = c["mention_attributes"]["kind"]
    # a category counts its subcategories too
    assert kind["cats"]["mound"]["mentions"] == 1
    assert kind["cats"]["long_mound"]["mentions"] == 1
    assert (kind["nf"], kind["unsure"]) == (1, 1)
    # text answers are not counted as categories
    assert c["mention_attributes"]["correction"]["cats"] == {}
    assert c["text_attributes"]["size"]["unsure"] == 1
    assert c["mention_types"]["thing"]["mentions"] == 3
    assert c["mention_types"]["nothing_fits"]["mentions"] == 1
    rows = {r["id"]: r for r in index(corpus)["texts"]}
    assert rows["t2"]["missing"] is True
    assert rows["t1"]["bad"] == 0


def test_mentions_and_search(folder):
    corpus = Corpus(folder)
    corpus.refresh()
    found = mentions(corpus, {"attr": "kind", "value": "mound"})
    assert [r["mention"] for r in found["rows"]] == ["1"]
    assert found["rows"][0]["hit"] == "barrow"
    left_open = mentions(corpus, {"type": "nothing_fits"})
    assert [r["hit"] for r in left_open["rows"]] == ["east"]
    assert search(corpus, "long BARROW") == ["t1"]  # case and line breaks ignored
    assert search(corpus, "a ship", "annotations") == ["t1"]  # unsure reasons too
    assert search(corpus, "a ship", "text") == []


def test_kwic():
    assert kwic("one two three four five", 8, 13, 1) == ("… two ", "three", " four …")


def test_reads_changes(folder):
    corpus = Corpus(folder)
    corpus.refresh()
    path = folder / "annotations" / "t2.yaml"
    path.write_text("codebook_version: 1\nby: later\nmentions: []\nanswers:\n  size: big\n")
    corpus.refresh()
    assert corpus.annotations["t2"]["by"] == "later"
    path.write_text("codebook_version: 1\nby: [broken\n")
    corpus.refresh()
    assert "error" in corpus.annotations["t2"]


@pytest.fixture
def running(folder):
    """The server on a free port, for one test."""
    handler = type("TestHandler", (server.Handler,), {"corpus": Corpus(folder)})
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()
    httpd.server_close()


def get(url: str) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(url) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def test_server_answers(running):
    status, body = get(running + "/api/meta")
    assert status == 200
    meta = json.loads(body)
    assert (meta["texts"], meta["annotated"], meta["latest"]) == (2, 1, 1)
    status, body = get(running + "/api/text/t1")
    assert json.loads(body)["annotation"]["by"] == "tester"
    assert get(running + "/api/text/nope")[0] == 404
    assert get(running + "/api/nothing")[0] == 404


def test_server_serves_the_built_page(running):
    """The page is built into the package, and every other path gets it too."""
    status, body = get(running + "/")
    assert status == 200 and b'<div id="app">' in body
    assert get(running + "/texts/deep/link")[1] == body
    assert get(running + "/../../pyproject.toml")[1] == body  # nothing outside the page


def test_app_files_stay_inside(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "APP", tmp_path / "app")
    (tmp_path / "app" / "assets").mkdir(parents=True)
    (tmp_path / "app" / "index.html").write_text("page")
    (tmp_path / "app" / "assets" / "a.js").write_text("js")
    (tmp_path / "secret.txt").write_text("no")
    assert server.app_file("/assets/a.js").name == "a.js"
    assert server.app_file("/../secret.txt").name == "index.html"
    assert server.app_file("/missing").name == "index.html"


def test_view_needs_a_codebook(tmp_path, capsys):
    assert main(["view", str(tmp_path)]) == 1
    assert "There is no codebook.yaml" in capsys.readouterr().err


def test_review_uses_status_rules(folder):
    corpus = Corpus(folder)
    corpus.refresh()
    report = server.api(corpus, "review", {})
    assert ("category", "other", "kind") in [e["key"] for e in report["unused"]]
    assert report["recheck"] == []
    (folder / "codebook.yaml").write_text(CODEBOOK.replace("A thing.", "An object."))
    project.save(project.load(folder), "narrow the definition")
    corpus.refresh()
    assert server.review(corpus)["recheck"] == [
        {"id": "t1", "changes": [str(c) for c in project.load(folder).to_recheck()["t1"]]}
    ]
    (folder / "annotations/t1.yaml").write_text("broken: [")
    corpus.refresh()
    assert server.review(corpus)["problems"]
    assert "unavailable" in server.review(Corpus(folder, check=False))


def test_refresh_and_review_reuse_unchanged_files(folder, monkeypatch):
    corpus = Corpus(folder)
    corpus.refresh()
    first = corpus.annotations["t1"]
    reads = []
    original = project._read_text

    def track(path, where, problems):
        reads.append(where)
        return original(path, where, problems)

    monkeypatch.setattr(project, "_read_text", track)
    corpus.refresh()
    assert server.review(corpus)["unused"]
    assert not reads
    (folder / "texts/t2.txt").write_text("New words.")
    corpus.refresh()
    assert reads == ["texts/t2.txt"]
    assert corpus.annotations["t1"] is first
    assert "has changed" in server.review(corpus)["problems"][0]
    (folder / "texts/t1.txt").write_text("No matching words.")
    corpus.refresh()
    assert corpus.annotations["t1"]["mentions"][0]["state"] == MISSING
    assert corpus.annotations["t1"]["problems"]


def test_unfinished_files_remain_readable(folder):
    path = folder / "annotations/t1.yaml"
    path.write_text(ANNOTATION.replace("occurrence: 2", "").replace("long_mound", "unknown"))
    corpus = Corpus(folder)
    corpus.refresh()
    first = corpus.annotations["t1"]["mentions"][0]
    assert first["state"] == AMBIGUOUS and first["start"] == 4 and first["places"] == 3
    assert first["answers"]["kind"] == {"v": ["unknown"]}
    assert corpus.project.annotations["t1"].mentions[0].span is None
    assert server.review(corpus)["problems"] == project.load(folder).annotation_problems
    path.unlink()
    corpus.refresh()
    assert "t1" not in corpus.annotations
    assert "problems" not in server.review(corpus)


def test_refresh_after_version_damage_and_repair(folder):
    path = folder / "versions/0001.yaml"
    saved = path.read_bytes()
    corpus = Corpus(folder)
    corpus.refresh()
    path.write_text("broken: [")
    corpus.refresh()
    assert corpus.latest is None
    assert corpus.annotations["t1"]["by"] == "tester"
    assert corpus.annotations["t1"]["problems"]
    assert "Restore it" in server.review(corpus)["problems"][0]
    path.write_bytes(saved)
    corpus.refresh()
    assert corpus.latest == 1 and not corpus.annotations["t1"]["problems"]
    assert "problems" not in server.review(corpus)


def test_view_without_check_keeps_unfinished_relations(folder):
    (folder / "codebook.yaml").unlink()
    (folder / "annotations/t1.yaml").write_text(
        ANNOTATION + "relations: [{from: 1, to: 2, type: {unsure: ' why '}, answers: {x: []}}]"
    )
    corpus = Corpus(folder, check=False)
    corpus.refresh()
    assert corpus.draft is None and corpus.problems
    data = corpus.annotations["t1"]
    assert "problems" not in data
    assert data["relations"] == [
        {
            "from": "1",
            "to": "2",
            "type": "unsure",
            "type_reason": "why",
            "answers": {"x": {"v": []}},
        }
    ]
    assert "unavailable" in server.review(corpus)
