"""`agentkit global capture` keeps hand edits as overlay entries (S6.1.2)."""

import json
import shutil
import tomllib

import pytest
from rn_forge.cli import ExitCode, run
from rn_forge.commons.fs.state import StateStore
from rn_forge.commons.generation import StateEntry

from rn_forge.agentkit import findings as findings_module
from rn_forge.agentkit.main import app

SETTINGS = ".claude/settings.json"
CLAUDE_MD = ".claude/CLAUDE.md"
STYLE = ".claude/output-styles/concise.md"
CODEX = ".codex/config.toml"
OVERLAY = ".rn-forge/share/agentkit/config.toml"
STATE = ".rn-forge/share/agentkit/state.json"


def _effort(home):
    path = home / SETTINGS
    data = json.loads(path.read_text())
    data["effortLevel"] = "high"
    path.write_text(json.dumps(data, indent=2) + "\n")


def _hook(home):
    path = home / SETTINGS
    data = json.loads(path.read_text())
    data["hooks"]["PreToolUse"][0]["hooks"][0]["command"] = "/bin/true"
    path.write_text(json.dumps(data, indent=2) + "\n")


def _block(home):
    path = home / CLAUDE_MD
    text = path.read_text()
    path.write_text(
        text.replace("## Bias to action\n", "## Bias to action\n\nhand line\n", 1)
    )


def _style(home):
    path = home / STYLE
    path.write_text(path.read_text() + "hand line\n")


def _style_gone(home):
    (home / STYLE).unlink()


def _skill(home):
    shutil.rmtree(home / ".claude/skills/deliver")


def _doctor(capsys):
    capsys.readouterr()
    run(app, ["--json", "global", "doctor"])
    found = json.loads(capsys.readouterr().out)["findings"]
    return {f["path"]: (f["code"], f["severity"]) for f in found}


@pytest.fixture
def home(tmp_path, monkeypatch, capsys):
    path = tmp_path / "home"
    path.mkdir()
    monkeypatch.setenv("HOME", str(path))
    monkeypatch.setenv("RNF_HOME", str(path / ".rn-forge"))
    monkeypatch.setattr(findings_module.SubprocessRunner, "which", lambda _s, _n: True)
    return path


def _applied(home, overlay=None):
    if overlay is not None:
        path = home / OVERLAY
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(overlay)
    assert run(app, ["global", "apply"]) == ExitCode.OK


def _overlay(home):
    path = home / OVERLAY
    return tomllib.loads(path.read_text()) if path.exists() else {}


def _state(home):
    return StateStore(home / STATE, entry_type=StateEntry).load()


def _codex_effort(home):
    path = home / CODEX
    text = path.read_text()
    new = text.replace(
        'model_reasoning_effort = "medium"', 'model_reasoning_effort = "high"'
    )
    assert new != text
    path.write_text(new)


def _rows(capsys, *args):
    capsys.readouterr()
    code = run(app, ["global", "capture", *args])
    return code, capsys.readouterr().out.splitlines()


def _tree(root):
    return {str(p): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def test_s6_1_2_repo_group_has_no_capture():
    assert run(app, ["repo", "capture"]) == ExitCode.USAGE


def test_s6_1_2_clean_install_has_nothing_to_capture(home, capsys):
    _applied(home)
    assert _rows(capsys) == (ExitCode.OK, [])
    capsys.readouterr()
    assert run(app, ["--json", "global", "capture"]) == ExitCode.OK
    assert json.loads(capsys.readouterr().out) == []


def test_s6_1_2_settings_key_is_captured(home, capsys):
    _applied(home)
    _effort(home)
    before = (home / SETTINGS).read_bytes()
    assert _rows(capsys) == (ExitCode.OK, ["captured claude.effortLevel"])
    assert _overlay(home)["claude"]["effortLevel"] == "high"
    assert _doctor(capsys) == {}
    assert run(app, ["global", "apply"]) == ExitCode.OK
    assert (home / SETTINGS).read_bytes() == before


def test_s6_1_2_codex_settings_key_is_captured(home, capsys):
    _applied(home)
    _codex_effort(home)
    before = (home / CODEX).read_bytes()
    assert _rows(capsys) == (
        ExitCode.OK,
        ["captured codex.model_reasoning_effort"],
    )
    assert _overlay(home)["codex"]["model_reasoning_effort"] == "high"
    assert _doctor(capsys) == {}
    assert run(app, ["global", "apply"]) == ExitCode.OK
    assert (home / CODEX).read_bytes() == before


def test_s6_1_2_existing_overlay_is_kept_and_value_replaced(home, capsys):
    _applied(
        home,
        '[claude]\neffortLevel = "low"\noutputStyle = "concise"\n\n'
        '[claude.skills]\ndisabled = ["spec"]\n',
    )
    _effort(home)
    _skill(home)
    code, _ = _rows(capsys)
    assert code == ExitCode.OK
    claude = _overlay(home)["claude"]
    assert claude["effortLevel"] == "high"
    assert claude["outputStyle"] == "concise"
    assert claude["skills"]["disabled"] == ["spec", "deliver"]
    assert _doctor(capsys) == {}


def test_s6_1_2_removed_skill_is_disabled(home, capsys):
    _applied(home)
    _skill(home)
    before = set(_state(home))
    assert _rows(capsys) == (ExitCode.OK, ["disabled claude skill deliver"])
    assert _overlay(home)["claude"]["skills"]["disabled"] == ["deliver"]
    after = set(_state(home))
    assert ".claude/skills/deliver/SKILL.md" not in after
    assert ".claude/skills/spec/SKILL.md" in after
    assert after == before - {".claude/skills/deliver/SKILL.md"}
    assert _doctor(capsys) == {}
    assert run(app, ["global", "apply"]) == ExitCode.OK


def test_s6_1_2_removed_codex_skill_and_claude_subagent(home, capsys):
    _applied(home)
    shutil.rmtree(home / ".codex/skills/spec")
    (home / ".claude/agents/developer.md").unlink()
    code, rows = _rows(capsys)
    assert code == ExitCode.OK
    assert set(rows) == {
        "disabled codex skill spec",
        "disabled claude agent developer",
    }
    overlay = _overlay(home)
    assert overlay["codex"]["skills"]["disabled"] == ["spec"]
    assert overlay["claude"]["agents"]["disabled"] == ["developer"]
    assert _doctor(capsys) == {}


def test_s6_1_2_mixed_settings_file_captures_neither(home, capsys):
    _applied(home)
    _effort(home)
    _hook(home)
    state = _state(home)
    data = (home / SETTINGS).read_bytes()
    code, rows = _rows(capsys)
    assert code == ExitCode.FAILURE
    assert rows == ["not capturable .claude/settings.json (drift): hooks"]
    assert not (home / OVERLAY).exists()
    assert _state(home) == state
    assert (home / SETTINGS).read_bytes() == data


def test_s6_1_2_key_absent_on_disk_is_not_capturable(home, capsys):
    _applied(home)
    path = home / SETTINGS
    data = json.loads(path.read_text())
    del data["effortLevel"]
    path.write_text(json.dumps(data, indent=2) + "\n")
    state = _state(home)
    code, rows = _rows(capsys)
    assert code == ExitCode.FAILURE
    assert rows == ["not capturable .claude/settings.json (drift): effortLevel"]
    assert not (home / OVERLAY).exists()
    assert _state(home) == state


@pytest.mark.parametrize(
    ("edit", "row"),
    [
        (_hook, "not capturable .claude/settings.json (drift): hooks"),
        (_block, "not capturable .claude/CLAUDE.md (drift)"),
        (_style, "not capturable .claude/output-styles/concise.md (drift)"),
        (_style_gone, "not capturable .claude/output-styles/concise.md (missing)"),
    ],
)
def test_s6_1_2_other_changes_are_not_capturable(home, capsys, edit, row):
    _applied(home)
    edit(home)
    state = _state(home)
    tree = _tree(home / ".claude")
    code, rows = _rows(capsys)
    assert code == ExitCode.FAILURE
    assert rows == [row]
    assert not (home / OVERLAY).exists()
    assert _state(home) == state
    assert _tree(home / ".claude") == tree


def test_s6_1_2_dry_run_writes_nothing(home, capsys):
    _applied(home)
    _effort(home)
    _skill(home)
    state = _state(home)
    data = (home / SETTINGS).read_bytes()
    code, rows = _rows(capsys, "--dry-run")
    assert code == ExitCode.OK
    assert rows == ["disabled claude skill deliver", "captured claude.effortLevel"]
    assert not (home / OVERLAY).exists()
    assert _state(home) == state
    assert (home / SETTINGS).read_bytes() == data


def test_s6_1_2_json_rows(home, capsys):
    _applied(home)
    _effort(home)
    _skill(home)
    capsys.readouterr()
    assert run(app, ["--json", "global", "capture", "--dry-run"]) == ExitCode.OK
    assert json.loads(capsys.readouterr().out) == [
        {"status": "disabled", "agent": "claude", "type": "skill", "name": "deliver"},
        {"status": "captured", "agent": "claude", "key": "effortLevel"},
    ]
    assert run(app, ["global", "capture"]) == ExitCode.OK
    _hook(home)
    capsys.readouterr()
    code = run(app, ["--json", "global", "capture", "--dry-run"])
    assert code == ExitCode.FAILURE
    rows = json.loads(capsys.readouterr().out)
    assert {
        "status": "not capturable",
        "path": ".claude/settings.json",
        "action": "drift",
        "keys": ["hooks"],
    } in rows


def test_s6_1_2_agent_option_limits_capture(home, capsys):
    _applied(home)
    _effort(home)
    _codex_effort(home)
    code, rows = _rows(capsys, "--agent", "codex")
    assert code == ExitCode.OK
    assert rows == ["captured codex.model_reasoning_effort"]
    assert "claude" not in _overlay(home)
    assert _doctor(capsys) == {SETTINGS: ("agentkit.drift", "error")}


def test_s6_1_2_invalid_overlay_refuses(home, capsys):
    _applied(home)
    _effort(home)
    path = home / OVERLAY
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("[bogus]\nx = 1\n")
    state = _state(home)
    code, _ = _rows(capsys)
    assert code == ExitCode.FAILURE
    assert path.read_text() == "[bogus]\nx = 1\n"
    assert _state(home) == state
