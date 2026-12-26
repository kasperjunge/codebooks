"""Interactive presentation and the plain output used by agents."""

import re
import sys

import pytest

from codebooks.cli import main


def plain(text):
    return re.sub(r"\033\[[0-9;]*m", "", text)


@pytest.fixture
def tty(monkeypatch, capsys):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    monkeypatch.setenv("COLUMNS", "90")
    monkeypatch.setattr(type(sys.stdout), "isatty", lambda self: True)


def help_text(capsys, *args):
    with pytest.raises(SystemExit) as result:
        main([*args, "--help"])
    assert result.value.code == 0
    return capsys.readouterr().out


def test_help(capsys, tty, monkeypatch):
    body = help_text(capsys)
    assert "( o.o )" in body and "Discover the categories" in body
    assert "38;5;37mcommands:" in body and "38;5;208mstatus" in body
    monkeypatch.setenv("COLUMNS", "40")
    assert "Discover the categories" not in help_text(capsys)
    sub = help_text(capsys, "status")
    assert "( o.o )" not in sub and "38;5;208m--all" in sub


@pytest.mark.parametrize("mode", ["pipe", "NO_COLOR", "dumb"])
def test_plain_output(folder, tty, monkeypatch, mode):
    if mode == "pipe":
        monkeypatch.setattr(sys.stdout, "isatty", lambda: False)
    elif mode == "NO_COLOR":
        monkeypatch.setenv("NO_COLOR", "1")
    else:
        monkeypatch.setenv("TERM", "dumb")
    body = help_text(folder.capsys)
    assert "( o.o )" not in body and "\033" not in body
    assert folder.run("check") == (0, "No problems. Texts: 1, annotated: 1.\n")
    assert "\033" not in folder.run("status")[1]


def test_status(folder, tty, monkeypatch):
    folder.write("texts/r13.txt", "A survey.")
    code, body = folder.run("status")
    assert code == 0
    assert "38;5;37mPurpose:" in body and "38;5;37mStopping signal:" in body
    assert "38;5;37mTexts not annotated" in body and "38;5;208m(1)" in body
    monkeypatch.setenv("COLUMNS", "42")
    narrow = folder.run("status")[1]
    assert "\n    " in narrow
    assert plain(narrow).split() == plain(body).split()


def test_messages(folder, tty):
    assert plain(folder.run("check")[1]).startswith("+ No problems.")
    folder.write("texts/wrong.md", "A survey.")
    code, body = folder.run("check")
    assert code == 1 and plain(body).startswith("! 1 problem:")
    assert "texts/wrong.md" in body


def test_stderr_is_independent(tmp_path, tty, monkeypatch, capsys):
    monkeypatch.setattr(sys.stdout, "isatty", lambda: False)
    assert main(["check", str(tmp_path)]) == 1
    error = capsys.readouterr().err
    assert "38;5;208m!" in error
    monkeypatch.setattr(sys.stderr, "isatty", lambda: False)
    assert main(["check", str(tmp_path)]) == 1
    assert capsys.readouterr().err == plain(error)[2:]
