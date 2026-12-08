from pathlib import Path

import pytest
from rn_forge.cli import run
from rn_forge.commons.fs.hashing import ContentHash
from rn_forge.commons.fs.state import StateStore
from rn_forge.commons.generation import ArtifactKind, StateEntry

from rn_forge.agentkit.main import app

SNAP = Path(__file__).parent / "snapshots" / "skills"
NAMES = ("deliver", "sonar-cleanup")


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


def test_s3_2_1_claude_copies_match_snapshots(home):
    assert run(app, ["global", "apply"]) == 0
    for name in NAMES:
        installed = home / ".claude/skills" / name / "SKILL.md"
        assert installed.read_bytes() == (SNAP / name / "SKILL.md").read_bytes()


def test_s3_2_1_codex_copies_have_codex_front_matter(home):
    assert run(app, ["global", "apply"]) == 0
    for name in NAMES:
        text = (home / ".codex/skills" / name / "SKILL.md").read_text()
        assert text.startswith("---\n")
        front = text.split("---\n")[1]
        keys = [line.split(":", 1)[0] for line in front.splitlines() if line]
        assert sorted(keys) == ["description", "name"]
        assert f"name: {name}" in front
        assert "allowed-tools" not in text
        assert text == (home / ".claude/skills" / name / "SKILL.md").read_text()


def test_s3_2_1_disabled_skill_is_removed_on_apply(home):
    assert run(app, ["global", "apply"]) == 0
    overlay(home, '[codex]\nskills.disabled = ["sonar-cleanup"]\n')
    assert run(app, ["global", "apply"]) == 0
    assert not (home / ".codex/skills/sonar-cleanup/SKILL.md").exists()
    assert (home / ".codex/skills/deliver/SKILL.md").exists()
    assert (home / ".claude/skills/sonar-cleanup/SKILL.md").exists()
    state = StateStore(
        home / ".rn-forge/share/agentkit/state.json", entry_type=StateEntry
    ).load()
    assert ".codex/skills/sonar-cleanup/SKILL.md" not in state


def test_s3_2_1_disabled_must_be_a_list(home, capsys):
    overlay(home, '[codex]\nskills.disabled = "sonar-cleanup"\n')
    assert run(app, ["global", "apply"]) == 1
    captured = capsys.readouterr()
    assert "skills.disabled" in captured.out + captured.err


def test_s8_2_1_spec_copies_match_snapshot(home):
    assert run(app, ["global", "apply"]) == 0
    expected = (SNAP / "spec" / "SKILL.md").read_bytes()
    for agent in (".claude", ".codex"):
        installed = home / agent / "skills/spec/SKILL.md"
        assert installed.read_bytes() == expected


def test_s8_2_1_spec_front_matter(home):
    assert run(app, ["global", "apply"]) == 0
    text = (home / ".claude/skills/spec/SKILL.md").read_text()
    front = text.split("---\n")[1]
    keys = [line.split(":", 1)[0] for line in front.splitlines() if line]
    assert sorted(keys) == ["description", "name"]
    assert "name: spec" in front.splitlines()
    assert "allowed-tools" not in text


def test_s8_2_1_disabled_spec_is_removed_on_apply(home):
    assert run(app, ["global", "apply"]) == 0
    assert (home / ".claude/skills/spec/SKILL.md").exists()
    assert (home / ".codex/skills/spec/SKILL.md").exists()
    overlay(home, '[codex]\nskills.disabled = ["spec"]\n')
    assert run(app, ["global", "apply"]) == 0
    assert not (home / ".codex/skills/spec/SKILL.md").exists()
    assert (home / ".claude/skills/spec/SKILL.md").exists()
    assert (home / ".codex/skills/deliver/SKILL.md").exists()
    state = StateStore(
        home / ".rn-forge/share/agentkit/state.json", entry_type=StateEntry
    ).load()
    assert ".codex/skills/spec/SKILL.md" not in state


def test_s8_3_1_deliver_copies_match_snapshot(home):
    assert run(app, ["global", "apply"]) == 0
    snap = SNAP / "deliver" / "SKILL.md"
    text = snap.read_text()
    assert "name: deliver" in text.split("---\n")[1].splitlines()
    for agent in (".claude", ".codex"):
        assert (home / agent / "skills/deliver/SKILL.md").read_text() == text


def test_s8_3_1_apply_removes_the_old_skill(home):
    assert run(app, ["global", "apply"]) == 0
    store = StateStore(
        home / ".rn-forge/share/agentkit/state.json", entry_type=StateEntry
    )
    rels = []
    for agent in (".claude", ".codex"):
        rel = f"{agent}/skills/dev-team-orchestration/SKILL.md"
        path = home / rel
        path.parent.mkdir(parents=True)
        path.write_text("old\n")
        store.record_many(
            {
                rel: StateEntry(
                    path=rel,
                    kind=ArtifactKind.MANAGED,
                    content_hash=ContentHash.of("old\n"),
                )
            }
        )
        rels.append(rel)
    assert run(app, ["global", "apply"]) == 0
    state = store.load()
    text = (SNAP / "deliver" / "SKILL.md").read_text()
    for agent, rel in zip((".claude", ".codex"), rels, strict=True):
        assert not (home / rel).exists()
        assert rel not in state
        assert (home / agent / "skills/deliver/SKILL.md").read_text() == text


def _deliver_parts() -> tuple[str, str]:
    text = (SNAP / "deliver" / "SKILL.md").read_text()
    _, front, body = text.split("---\n", 2)
    return front, " ".join(body.split())


def test_s8_3_2_front_matter():
    front, _ = _deliver_parts()
    keys = [line.split(":", 1)[0] for line in front.splitlines() if line]
    assert sorted(keys) == ["description", "name"]
    assert "name: deliver" in front.splitlines()
    assert "orchestrate the implementation" in front
    assert "hand stories to Codex/Sonnet" in front
    assert "release" in front.lower()


def test_s8_3_2_body_names_release_mode_terms():
    _, flat = _deliver_parts()
    terms = [
        "`developer`",
        "`po`",
        "`spec`",
        ".plan.md",
        ".run-log.md",
        "wip/",
        "resume",
    ]
    assert [t for t in terms if t not in flat] == []


def test_s8_3_2_restated_brief_rules_are_gone():
    _, flat = _deliver_parts()
    assert "Goal, Settled, Current behaviour" not in flat
