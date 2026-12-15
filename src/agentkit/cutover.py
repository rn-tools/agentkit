"""Detect a v0 installation and its state file."""

import re
from pathlib import Path

from rn_forge.commons.findings import Finding, Severity
from rn_forge.commons.fs.documents import JsonUtils
from rn_forge.tooling.install import ToolHome


def _state_path(root: Path) -> Path:
    return root / "share" / "agentkit" / "state.json"


def is_v0_state(path: Path) -> bool:
    """Return whether the file contains a JSON object without a schema version."""
    if not path.is_file():
        return False
    try:
        document = JsonUtils.load(path.read_text(encoding="utf-8"))
    except ValueError, FileNotFoundError:
        return False
    return isinstance(document, dict) and "schema_version" not in document


def check_v0(home: ToolHome) -> list[Finding]:
    """Report the runbook steps for an old install or state file."""
    install = home.root / "agentkit"
    state = _state_path(home.root)
    findings: list[Finding] = []
    if install.is_dir() and any(
        re.fullmatch(r"v\d+\.\d+\.\d+", child.name) and child.is_dir()
        for child in install.iterdir()
    ):
        findings.append(
            Finding(
                "agentkit.v0-install",
                Severity.WARNING,
                f"old agentkit install at {install} (v0 layout): move it aside, "
                "see docs/runbooks/cutover-from-v0.md step 2",
            )
        )
    if is_v0_state(state):
        findings.append(
            Finding(
                "agentkit.v0-state",
                Severity.ERROR,
                f"old-format state file {state}: see docs/runbooks/cutover-from-v0.md step 4",
            )
        )
    return findings
