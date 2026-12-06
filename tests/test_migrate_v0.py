import pytest
from rn_forge.cli import ExitCode, run
from rn_forge.commons.findings import Severity
from rn_forge.commons.generation import Artifact, ArtifactKind
from rn_forge.tooling.install import ToolHome, doctor

from rn_forge.agentkit import adapters
from rn_forge.agentkit import findings as findings_module
from rn_forge.agentkit.main import app
from rn_forge.agentkit.product import PRODUCT

V0 = rb"""{
  "/abs/home/.claude/CLAUDE.md": {
    "hash": "0c25\u2026",
    "last_applied": "2026-09-04T20:04:33+00:00",
    "path": "/abs/home/.claude/CLAUDE.md",
    "source_layer": "packaged"
  }
}
"""


@pytest.fixture
def home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("RNF_HOME", str(home / ".rn-forge"))
    monkeypatch.setattr(
        adapters,
        "render",
        lambda target, agents, sources: [
            Artifact(".agent/one.md", ArtifactKind.MANAGED, "one\n")
        ],
    )
    return home


@pytest.fixture
def which(monkeypatch):
    missing: set[str] = set()
    monkeypatch.setattr(
        findings_module.shutil,
        "which",
        lambda name: None if name in missing else f"/usr/bin/{name}",
    )
    return missing


@pytest.fixture
def state(home):
    return home / ".rn-forge" / "share" / "agentkit" / "state.json"


def _doctor(home):
    return doctor(PRODUCT, home=ToolHome("agentkit", home / ".rn-forge"))


def _write_v0(state):
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_bytes(V0)


def test_s4_2_1_doctor_reports_v0_install(home, which):
    install = home / ".rn-forge" / "agentkit"
    (install / "v0.5.0").mkdir(parents=True)
    (install / "current").symlink_to("v0.5.0")
    findings = [f for f in _doctor(home) if f.code == "agentkit.v0-install"]
    assert len(findings) == 1
    assert findings[0].severity is Severity.WARNING
    assert "step 2" in findings[0].message


def test_s4_2_1_versions_layout_is_not_v0(home, which):
    (home / ".rn-forge" / "agentkit" / "versions" / "0.1.0").mkdir(parents=True)
    assert all(f.code != "agentkit.v0-install" for f in _doctor(home))


def test_s4_2_1_doctor_reports_v0_state(home, which, state):
    _write_v0(state)
    findings = [f for f in _doctor(home) if f.code == "agentkit.v0-state"]
    assert len(findings) == 1
    assert findings[0].severity is Severity.ERROR
    assert "step 4" in findings[0].message


def test_s4_2_1_v1_state_is_not_v0(home, which):
    assert run(app, ["global", "apply"]) == ExitCode.OK
    assert all(f.code != "agentkit.v0-state" for f in _doctor(home))
