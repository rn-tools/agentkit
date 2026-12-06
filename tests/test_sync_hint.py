import json
import subprocess

import pytest
from rn_forge.cli import ExitCode, run
from rn_forge.commons.fs.blocks import ManagedBlock
from rn_forge.commons.generation import Artifact, ArtifactKind

from rn_forge.agentkit import adapters
from rn_forge.agentkit.main import app

ARTIFACTS = [
    Artifact(".agent/one.md", ArtifactKind.MANAGED, "one\n"),
    Artifact(
        ".agent/rules.md",
        ArtifactKind.BLOCK,
        "rule\n",
        ManagedBlock("rn-forge agentkit", comment="<!--"),
    ),
]

HINT = "suggestion(s) for the instruction files; run agentkit {} doctor"


@pytest.fixture
def home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("RNF_HOME", str(home / ".rn-forge"))
    monkeypatch.setattr(adapters, "render", lambda target, agents, sources: ARTIFACTS)
    return home


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    return repo


def _placeholder(home):
    (home / ".claude").mkdir()
    (home / ".claude" / "CLAUDE.md").write_text("Replace this line.\n")


def _run(capsys, *args):
    capsys.readouterr()
    code = run(app, list(args))
    return code, capsys.readouterr().out


def _lines(out):
    return [line for line in out.splitlines() if line.strip()]


def test_s7_3_1_global_apply_prints_the_hint(home, capsys):
    _placeholder(home)
    code, out = _run(capsys, "global", "apply")
    lines = _lines(out)
    assert code == ExitCode.OK
    assert lines[-1] == "1 " + HINT.format("global")
    assert any(line == "create .agent/one.md" for line in lines[:-1])


def test_s7_3_1_repo_apply_prints_the_hint(home, repo, capsys):
    (repo / "AGENTS.md").write_text("Replace this line.\n")
    code, out = _run(capsys, "repo", "apply", "--path", str(repo))
    assert code == ExitCode.OK
    assert _lines(out)[-1] == "1 " + HINT.format("repo")


def test_s7_3_1_hint_counts_every_suggestion(home, repo, capsys):
    (repo / "AGENTS.md").write_text("Replace this line.\nReplace this line.\n")
    _, out = _run(capsys, "repo", "apply", "--path", str(repo))
    assert _lines(out)[-1] == "2 " + HINT.format("repo")


def test_s7_3_1_no_hint_without_suggestions(home, capsys):
    _, out = _run(capsys, "global", "apply")
    assert "suggestion(s)" not in out


def test_s7_3_1_no_hint_when_nothing_was_written(home, capsys):
    _placeholder(home)
    _run(capsys, "global", "apply")
    _, out = _run(capsys, "global", "apply")
    assert "unchanged" in out
    assert "suggestion(s)" not in out


def test_s7_3_1_no_hint_on_dry_run(home, capsys):
    _placeholder(home)
    _, out = _run(capsys, "global", "apply", "--dry-run")
    assert "one.md" in out
    assert "suggestion(s)" not in out


def test_s7_3_1_json_is_unchanged(home, capsys):
    _placeholder(home)
    _, out = _run(capsys, "--json", "global", "apply")
    rows = json.loads(out)
    assert isinstance(rows, list)
    assert all({"path", "kind", "action"} <= set(row) for row in rows)
    assert "suggestion(s)" not in out


def test_s7_3_1_no_hint_when_quiet(home, capsys):
    _placeholder(home)
    _, out = _run(capsys, "--quiet", "global", "apply")
    assert out == ""
