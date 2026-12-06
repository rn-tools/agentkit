import json
import subprocess

import pytest
from rn_forge.cli import ExitCode, run
from rn_forge.commons.fs.blocks import ManagedBlock
from rn_forge.commons.fs.state import StateStore
from rn_forge.commons.generation import ArtifactKind, StateEntry

from rn_forge.agentkit import repository
from rn_forge.agentkit.main import app

KILN_AGENTS = (
    "# AGENTS.md\n\nBody text.\n\n"
    "<!-- BEGIN rn-forge kiln -->\n## Repository standard (kiln)\n\n"
    "kiln text.\n<!-- END rn-forge kiln -->\n"
)
M = (
    b"<!-- BEGIN rn-forge agentkit -->\n\n@AGENTS.md\n\n"
    b"<!-- END rn-forge agentkit -->\n"
)


@pytest.fixture
def home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("RNF_HOME", str(home / ".rn-forge"))
    return home


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / "myrepo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "AGENTS.md").write_text(KILN_AGENTS)
    return repo


def _state(repo):
    store = StateStore(repo / ".rn-forge/agentkit/state.json", entry_type=StateEntry)
    return store.load()


def test_s5_1_1_absent_claude_md_gets_only_the_block(home, repo):
    assert run(app, ["repo", "apply", "--path", str(repo)]) == ExitCode.OK
    assert (repo / "CLAUDE.md").read_bytes() == M
    assert _state(repo)["CLAUDE.md#rn-forge agentkit"].kind == ArtifactKind.BLOCK


def test_s5_1_1_body_is_kept_byte_for_byte(home, repo):
    claude = repo / "CLAUDE.md"
    body = b"# Claude\n\nNotes.\n"
    claude.write_bytes(body)
    args = ["repo", "apply", "--path", str(repo)]

    assert run(app, args) == ExitCode.OK
    assert claude.read_bytes() == body + b"\n" + M
    block = ManagedBlock("rn-forge agentkit", comment="<!--")
    assert block.extract(claude.read_text()) == "\n@AGENTS.md\n\n"
    assert run(app, args) == ExitCode.OK
    assert claude.read_bytes() == body + b"\n" + M


def test_s5_1_1_body_with_import_still_gets_block(home, repo):
    claude = repo / "CLAUDE.md"
    body = b"@AGENTS.md\n\n## Claude-only\n"
    claude.write_bytes(body)

    assert run(app, ["repo", "apply", "--path", str(repo)]) == ExitCode.OK
    assert claude.read_bytes() == body + b"\n" + M


def test_s5_1_1_apply_inserts_block_without_conflict(home, repo, capsys):
    (repo / "CLAUDE.md").write_bytes(b"# Claude\n")
    args = ["--json", "repo", "apply", "--dry-run", "--path", str(repo)]

    assert run(app, args) == ExitCode.OK
    changes = json.loads(capsys.readouterr().out)
    claude = next(row for row in changes if row["path"] == "CLAUDE.md")
    assert {key: claude[key] for key in ("action", "kind")} == {
        "action": "insert",
        "kind": "block",
    }
    assert all(row["action"] != "conflict" for row in changes)


def test_s5_1_1_block_written_without_repo_keys(home, repo):
    assert run(app, ["repo", "apply", "--path", str(repo)]) == ExitCode.OK
    assert (repo / "CLAUDE.md").read_bytes() == M
    assert (repo / "AGENTS.md").read_bytes() == KILN_AGENTS.encode()


def test_s5_1_1_remove_takes_block_keeps_body(home, repo):
    claude = repo / "CLAUDE.md"
    body = b"# Claude\n"
    claude.write_bytes(body)
    scope = ["--path", str(repo)]

    assert run(app, ["repo", "apply", *scope]) == ExitCode.OK
    assert claude.read_bytes() == body + b"\n" + M
    assert run(app, ["repo", "remove", *scope]) == ExitCode.OK
    assert claude.read_bytes() == body

    claude.unlink()
    assert run(app, ["repo", "apply", *scope]) == ExitCode.OK
    assert run(app, ["repo", "remove", *scope]) == ExitCode.OK


def test_s5_3_1_block_is_mdformat_stable(home, repo):
    mdformat = pytest.importorskip("mdformat")
    assert run(app, ["repo", "apply", "--path", str(repo)]) == ExitCode.OK
    text = (repo / "CLAUDE.md").read_text()
    assert mdformat.text(text, options={"wrap": 80}) == text


def test_s5_3_1_formatted_file_plans_unchanged(home, repo, capsys):
    mdformat = pytest.importorskip("mdformat")
    assert run(app, ["repo", "apply", "--path", str(repo)]) == ExitCode.OK
    claude = repo / "CLAUDE.md"
    claude.write_text(mdformat.text(claude.read_text(), options={"wrap": 80}))
    capsys.readouterr()
    args = ["--json", "repo", "apply", "--dry-run", "--path", str(repo)]
    assert run(app, args) == ExitCode.OK
    changes = json.loads(capsys.readouterr().out)
    row = next(change for change in changes if change["path"] == "CLAUDE.md")
    assert row["action"] == "unchanged"


def test_s5_3_1_old_block_is_out_of_date_not_drift(home, repo, capsys, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(repository, "CLAUDE_BODY", "@AGENTS.md\n")
        assert run(app, ["repo", "apply", "--path", str(repo)]) == ExitCode.OK
    doctor = ["--json", "repo", "doctor", "--path", str(repo)]
    capsys.readouterr()
    assert run(app, doctor) == ExitCode.OK
    found = json.loads(capsys.readouterr().out)["findings"]
    (finding,) = [f for f in found if f["path"] == "CLAUDE.md"]
    assert finding["severity"] == "warning"
    assert finding["code"] == "agentkit.out-of-date"

    assert run(app, ["repo", "apply", "--path", str(repo)]) == ExitCode.OK
    assert (repo / "CLAUDE.md").read_bytes() == M
    capsys.readouterr()
    assert run(app, doctor) == ExitCode.OK
    found = json.loads(capsys.readouterr().out)["findings"]
    assert [f for f in found if f["path"] == "CLAUDE.md"] == []
