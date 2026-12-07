from pathlib import Path

import pytest
from rn_forge.cli import run
from rn_forge.commons.fs.state import StateStore
from rn_forge.commons.generation import StateEntry

from rn_forge.agentkit.main import app

SNAP = Path(__file__).parent / "snapshots" / "agents"


@pytest.fixture
def home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("RNF_HOME", str(home / ".rn-forge"))
    return home


def overlay(home, text):
    path = home / ".rn-forge/share/agentkit/config.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _state(home):
    return StateStore(
        home / ".rn-forge/share/agentkit/state.json", entry_type=StateEntry
    ).load()


def test_s8_1_1_developer_matches_snapshot(home):
    assert run(app, ["global", "apply"]) == 0
    installed = home / ".claude/agents/developer.md"
    assert installed.read_bytes() == (SNAP / "developer.md").read_bytes()


def test_s8_1_1_front_matter(home):
    assert run(app, ["global", "apply"]) == 0
    text = (home / ".claude/agents/developer.md").read_text()
    assert text.startswith("---\n")
    front = text.split("---\n")[1]
    keys = [line.split(":", 1)[0] for line in front.splitlines() if line]
    assert sorted(keys) == ["description", "model", "name"]
    assert "name: developer" in front.splitlines()
    assert "model: sonnet" in front.splitlines()


def test_s8_1_1_codex_gets_no_agents(home):
    assert run(app, ["global", "apply"]) == 0
    assert not (home / ".codex/agents").exists()


def test_s8_1_1_recorded_in_state(home):
    assert run(app, ["global", "apply"]) == 0
    assert ".claude/agents/developer.md" in _state(home)


def test_s8_1_1_disabled_agent_is_removed_on_apply(home):
    assert run(app, ["global", "apply"]) == 0
    assert (home / ".claude/agents/developer.md").exists()
    overlay(home, '[claude]\nagents.disabled = ["developer"]\n')
    assert run(app, ["global", "apply"]) == 0
    assert not (home / ".claude/agents/developer.md").exists()
    assert ".claude/agents/developer.md" not in _state(home)
    assert (home / ".claude/skills/sonar-cleanup/SKILL.md").exists()


def test_s8_1_1_disabled_must_be_a_list(home, capsys):
    overlay(home, '[claude]\nagents.disabled = "developer"\n')
    assert run(app, ["global", "apply"]) == 1
    captured = capsys.readouterr()
    assert "agents.disabled" in captured.out + captured.err


def test_s8_1_1_remove_deletes_agent(home):
    assert run(app, ["global", "apply"]) == 0
    assert (home / ".claude/agents/developer.md").exists()
    assert run(app, ["global", "remove", "--yes"]) == 0
    assert not (home / ".claude/agents/developer.md").exists()


def test_s8_1_2_po_matches_snapshot(home):
    assert run(app, ["global", "apply"]) == 0
    installed = home / ".claude/agents/po.md"
    assert installed.read_bytes() == (SNAP / "po.md").read_bytes()


def test_s8_1_2_po_front_matter(home):
    assert run(app, ["global", "apply"]) == 0
    text = (home / ".claude/agents/po.md").read_text()
    assert text.startswith("---\n")
    front = text.split("---\n")[1]
    keys = [line.split(":", 1)[0] for line in front.splitlines() if line]
    assert sorted(keys) == ["description", "model", "name", "tools"]
    assert "name: po" in front.splitlines()
    assert "model: sonnet" in front.splitlines()
    assert "tools: Read, Grep, Glob" in front.splitlines()


def test_s8_1_2_po_recorded_in_state(home):
    assert run(app, ["global", "apply"]) == 0
    assert ".claude/agents/po.md" in _state(home)


def test_s8_1_2_disabled_po_is_removed_and_developer_stays(home):
    assert run(app, ["global", "apply"]) == 0
    assert (home / ".claude/agents/po.md").exists()
    overlay(home, '[claude]\nagents.disabled = ["po"]\n')
    assert run(app, ["global", "apply"]) == 0
    assert not (home / ".claude/agents/po.md").exists()
    assert ".claude/agents/po.md" not in _state(home)
    assert (home / ".claude/agents/developer.md").exists()
    assert ".claude/agents/developer.md" in _state(home)
