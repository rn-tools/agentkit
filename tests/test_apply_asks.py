import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from rn_forge.cli import ExitCode, run
from rn_forge.commons.generation import Artifact, ArtifactKind
from rn_forge.commons.runtime.console import AppConsole

from agentkit import adapters
from agentkit.main import app

KILN_AGENTS = (
    "# AGENTS.md\n\nBody text.\n\n"
    "<!-- BEGIN rn-forge kiln -->\n## Repository standard (kiln)\n\n"
    "kiln text.\n<!-- END rn-forge kiln -->\n"
)
ALL_KEYS = '[repo]\nworktree_root = "../{repo}-wt/"\n'
BLOCK = (
    "<!-- BEGIN rn-forge agentkit -->\n"
    "\n## Agent workflow\n\n"
    "- Worktrees: create each one under `../myrepo-wt/`.\n\n"
    "<!-- END rn-forge agentkit -->\n"
)

SET = ".fake/settings.json"
ARTIFACTS = [
    Artifact(".agent/one.md", ArtifactKind.MANAGED, "one\n"),
    Artifact(SET, ArtifactKind.KEYS, "", keys={"effortLevel": "high"}),
]


def tree_hash(path: Path) -> str:
    digest = hashlib.sha256()
    for file in sorted(p for p in path.rglob("*") if p.is_file()):
        digest.update(str(file.relative_to(path)).encode())
        digest.update(file.read_bytes())
    return digest.hexdigest()


@pytest.fixture
def home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("RNF_HOME", str(home / ".rn-forge"))
    return home


@pytest.fixture
def rendered(home, monkeypatch):
    monkeypatch.setattr(adapters, "render", lambda target, agents, sources: ARTIFACTS)


@pytest.fixture
def terminal(monkeypatch):
    answers: list[str] = []
    seen: list[str] = []

    def fake(self, msg, **kwargs):
        seen.append(msg)
        reply = answers.pop(0)
        if reply == "INTERRUPT":
            raise KeyboardInterrupt
        return reply

    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(AppConsole, "prompt", fake)
    return answers, seen


def drift(home):
    assert run(app, ["global", "apply"]) == ExitCode.OK
    (home / ".agent/one.md").write_text("edited\n")
    (home / SET).write_text(json.dumps({"effortLevel": "low"}))


def state(home):
    return json.loads((home / ".rn-forge/share/agentkit/state.json").read_text())


def entry(data, path):
    entries = data.get("entries", data)
    return [v for v in entries.values() if v.get("path") == path]


def backups(home, path):
    return list((home / ".rn-forge/share/agentkit/backups").glob(f"*/{path}"))


def out(capsys):
    captured = capsys.readouterr()
    return captured.out + captured.err


def test_s7_5_1_apply_asks_on_a_terminal(home, rendered, terminal):
    drift(home)
    terminal[0].extend(["y", "y"])
    assert run(app, ["global", "apply"]) == ExitCode.OK
    assert (home / ".agent/one.md").read_text() == "one\n"
    assert json.loads((home / SET).read_text())["effortLevel"] == "high"
    (one,) = backups(home, ".agent/one.md")
    assert one.read_text() == "edited\n"
    (setting,) = backups(home, SET)
    assert json.loads(setting.read_text())["effortLevel"] == "low"


def test_s7_5_1_apply_keeps_a_declined_change(home, rendered, terminal, capsys):
    drift(home)
    before = state(home)
    terminal[0].extend(["y", "n"])
    capsys.readouterr()
    assert run(app, ["global", "apply"]) == ExitCode.OK
    text = out(capsys)
    assert (home / ".agent/one.md").read_text() == "one\n"
    assert json.loads((home / SET).read_text()) == {"effortLevel": "low"}
    assert "keep .fake/settings.json" in text
    assert entry(state(home), SET) == entry(before, SET) != []
    capsys.readouterr()
    assert run(app, ["--json", "global", "doctor"]) == 1
    rows = json.dumps(json.loads(capsys.readouterr().out))
    assert "agentkit.drift" in rows
    assert SET in rows


def test_s7_5_1_diff_answer_shows_the_settings_key(home, rendered, terminal, capsys):
    drift(home)
    terminal[0].extend(["y", "d", "n"])
    capsys.readouterr()
    assert run(app, ["global", "apply"]) == ExitCode.OK
    text = out(capsys)
    assert "low" in text
    assert "high" in text
    assert "effortLevel" in text
    assert json.loads((home / SET).read_text()) == {"effortLevel": "low"}


def test_s7_5_1_apply_never_asks_without_a_terminal(home, rendered, terminal):
    drift(home)
    sys.stdin.isatty = lambda: False
    before = tree_hash(home)
    assert run(app, ["global", "apply"]) == 1
    assert terminal[1] == []
    assert tree_hash(home) == before


def test_s7_5_1_apply_never_asks_for_json_or_dry_run(home, rendered, terminal, capsys):
    drift(home)
    assert run(app, ["--json", "global", "apply"]) == 1
    assert run(app, ["global", "apply", "--dry-run"]) == 1
    text = out(capsys)
    assert ".agent/one.md" in text
    assert SET in text
    assert terminal[1] == []


def test_s7_5_1_force_all_overwrites_every_blocking_change(
    home, rendered, terminal, capsys
):
    drift(home)
    capsys.readouterr()
    assert run(app, ["global", "apply", "--force-all"]) == ExitCode.OK
    text = out(capsys)
    assert (home / ".agent/one.md").read_text() == "one\n"
    assert json.loads((home / SET).read_text())["effortLevel"] == "high"
    assert "Overwriting .agent/one.md (drift)" in text
    assert "Overwriting .fake/settings.json (drift)" in text
    assert terminal[1] == []


def test_s7_5_1_force_unknown_name_names_the_flag(home, rendered, capsys):
    drift(home)
    capsys.readouterr()
    assert run(app, ["global", "apply", "--force", "nope"]) == 1
    assert "--force 'nope' does not name a reported change" in out(capsys)


def test_s7_5_1_interrupt_writes_nothing(home, rendered, terminal):
    drift(home)
    terminal[0].append("INTERRUPT")
    before = tree_hash(home)
    assert run(app, ["global", "apply"]) == ExitCode.INTERRUPTED
    assert tree_hash(home) == before


def test_s7_5_1_repo_apply_asks(home, terminal, tmp_path):
    repo = tmp_path / "myrepo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "AGENTS.md").write_text(KILN_AGENTS)
    config = repo / ".rn-forge" / "agentkit" / "config.toml"
    config.parent.mkdir(parents=True)
    config.write_text(ALL_KEYS)
    args = ["repo", "apply", "--path", str(repo)]
    assert run(app, args) == ExitCode.OK
    text = (repo / "AGENTS.md").read_text()
    (repo / "AGENTS.md").write_text(text.replace("Worktrees", "Edited"))
    terminal[0].append("y")
    assert run(app, args) == ExitCode.OK
    assert (repo / "AGENTS.md").read_text() == KILN_AGENTS + "\n" + BLOCK


def test_s7_5_1_declined_missing_executable_is_kept(
    home, rendered, terminal, monkeypatch, capsys
):
    monkeypatch.setattr(
        adapters, "executable_paths", lambda target, agents: {".agent/one.md"}
    )
    assert run(app, ["global", "apply"]) == ExitCode.OK
    (home / ".agent/one.md").unlink()
    terminal[0].append("n")
    capsys.readouterr()
    assert run(app, ["global", "apply"]) == ExitCode.OK
    assert not (home / ".agent/one.md").exists()
    assert "keep .agent/one.md" in out(capsys)
