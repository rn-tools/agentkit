"""Reproduce each kind of drift `doctor` reports, and probe a hand-written overlay.

This pins today's behaviour (S6.1.1), which `capture` may change. Each case
starts from a real `global apply` under a temporary HOME, makes one hand edit,
and records what `doctor` reports, which user overlay entry would express the
edit (or none), and what `doctor` and a plain `apply` do once it is written.
"""

import json
import shutil

import pytest
from rn_forge.cli import ExitCode, run

from rn_forge.agentkit import findings as findings_module
from rn_forge.agentkit.main import app

SETTINGS = ".claude/settings.json"
CLAUDE_MD = ".claude/CLAUDE.md"
STYLE = ".claude/output-styles/concise.md"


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


def _skill(home):
    shutil.rmtree(home / ".claude/skills/deliver")


DRIFT = ("agentkit.drift", "error")
GONE = ("agentkit.state-file-gone", "warning")

# name -> (edit, overlay entry or None, doctor after edit,
#          doctor after entry, apply exit code, doctor after apply)
CASES = {
    "settings-key": (
        _effort,
        '[claude]\neffortLevel = "high"\n',
        {SETTINGS: DRIFT},
        {SETTINGS: DRIFT},
        ExitCode.FAILURE,
        {SETTINGS: DRIFT},
    ),
    "hook-command": (_hook, None, {SETTINGS: DRIFT}, None, None, None),
    "instruction-block": (_block, None, {CLAUDE_MD: DRIFT}, None, None, None),
    "managed-file": (_style, None, {STYLE: DRIFT}, None, None, None),
    "removed-skill": (
        _skill,
        '[claude.skills]\ndisabled = ["deliver"]\n',
        {".claude/skills/deliver/SKILL.md": ("agentkit.missing", "error"), None: GONE},
        {None: GONE},
        ExitCode.OK,
        {},
    ),
}


def _doctor(capsys):
    capsys.readouterr()
    run(app, ["--json", "global", "doctor"])
    found = json.loads(capsys.readouterr().out)["findings"]
    return {f["path"]: (f["code"], f["severity"]) for f in found}


@pytest.mark.parametrize("name", CASES)
def test_s6_1_1_capture_repro(tmp_path, monkeypatch, capsys, name):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("RNF_HOME", str(home / ".rn-forge"))
    monkeypatch.setattr(findings_module.SubprocessRunner, "which", lambda _s, _n: True)
    assert run(app, ["global", "apply"]) == ExitCode.OK
    assert _doctor(capsys) == {}
    edit, entry, after_edit, after_entry, apply_code, after_apply = CASES[name]
    edit(home)
    assert _doctor(capsys) == after_edit
    if entry is None:
        return
    overlay = home / ".rn-forge/share/agentkit/config.toml"
    overlay.parent.mkdir(parents=True, exist_ok=True)
    overlay.write_text(entry)
    assert _doctor(capsys) == after_entry
    assert run(app, ["global", "apply"]) == apply_code
    assert _doctor(capsys) == after_apply
