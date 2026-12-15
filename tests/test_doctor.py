import hashlib
import json
import subprocess

import pytest
from rn_forge.cli import ExitCode, run
from rn_forge.commons.findings import Finding, Severity
from rn_forge.commons.fs.blocks import ManagedBlock
from rn_forge.commons.generation import Artifact, ArtifactKind

from agentkit import adapters
from agentkit import findings as findings_module
from agentkit.doctor import finding_text
from agentkit.main import app

ARTIFACTS = [
    Artifact(".agent/one.md", ArtifactKind.MANAGED, "one\n"),
    Artifact(
        ".agent/rules.md",
        ArtifactKind.BLOCK,
        "rule\n",
        ManagedBlock("rn-forge agentkit", comment="<!--"),
    ),
]

SCOPES = ("global", "repo")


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


@pytest.fixture
def which(monkeypatch):
    """Stub `SubprocessRunner.which`; the returned set holds the missing programs."""
    missing: set[str] = set()
    monkeypatch.setattr(
        findings_module.SubprocessRunner,
        "which",
        lambda _self, name: name not in missing,
    )
    return missing


def _args(scope, repo, *args):
    return [scope, *args, *(["--path", str(repo)] if scope == "repo" else [])]


def _root(scope, home, repo):
    return home if scope == "global" else repo


def _doctor(capsys, *args):
    capsys.readouterr()
    code = run(app, ["--json", *args])
    return code, json.loads(capsys.readouterr().out)["findings"]


def _for(findings, path):
    return [f for f in findings if f["path"] == path]


def _tree(path):
    digest = hashlib.sha256()
    for file in sorted(p for p in path.rglob("*") if p.is_file()):
        digest.update(str(file.relative_to(path)).encode())
        digest.update(file.read_bytes())
    return digest.hexdigest()


@pytest.mark.parametrize("group", SCOPES)
@pytest.mark.parametrize("verb", ["plan", "diff", "review"])
def test_s7_2_1_removed_verbs(home, group, verb):
    assert run(app, [group, verb]) == ExitCode.USAGE


@pytest.mark.parametrize("scope", SCOPES)
def test_s7_2_1_out_of_date(home, repo, which, capsys, scope):
    code, found = _doctor(capsys, *_args(scope, repo, "doctor"))
    assert code == ExitCode.OK
    for path in (".agent/one.md", ".agent/rules.md"):
        (finding,) = _for(found, path)
        assert finding["severity"] == "warning"
        assert finding["code"] == "agentkit.out-of-date"
        assert finding["message"] == f"out of date; run agentkit {scope} apply"
        assert "line" not in finding


def test_s7_2_1_clean(home, which, capsys):
    assert run(app, ["global", "apply"]) == ExitCode.OK
    capsys.readouterr()
    assert run(app, ["global", "doctor"]) == ExitCode.OK
    assert capsys.readouterr().out == "no findings\n"


@pytest.mark.parametrize("scope", SCOPES)
def test_s7_2_1_drift_on_managed_file(home, repo, which, capsys, scope):
    root = _root(scope, home, repo)
    assert run(app, _args(scope, repo, "apply")) == ExitCode.OK
    (root / ".agent/one.md").write_text("edited\n")
    code, found = _doctor(capsys, *_args(scope, repo, "doctor"))
    assert code == 1
    (finding,) = _for(found, ".agent/one.md")
    assert finding["severity"] == "error"
    assert finding["code"] == "agentkit.drift"
    assert finding["message"] == (
        "changed by hand since agentkit last wrote it; "
        f"run agentkit {scope} apply to overwrite it (--force .agent/one.md without a terminal)"
    )


@pytest.mark.parametrize("inserted", ["extra\n", "\n"])
@pytest.mark.parametrize("scope", SCOPES)
def test_s7_2_1_drift_inside_block(home, repo, which, capsys, scope, inserted):
    root = _root(scope, home, repo)
    assert run(app, _args(scope, repo, "apply")) == ExitCode.OK
    file = root / ".agent/rules.md"
    file.write_text(file.read_text().replace("rule\n", "rule\n" + inserted, 1))
    code, found = _doctor(capsys, *_args(scope, repo, "doctor"))
    assert code == 1
    assert "agentkit.drift" in [f["code"] for f in _for(found, ".agent/rules.md")]


@pytest.mark.parametrize("scope", SCOPES)
def test_s7_2_1_text_outside_block_is_not_drift(home, repo, which, capsys, scope):
    root = _root(scope, home, repo)
    assert run(app, _args(scope, repo, "apply")) == ExitCode.OK
    file = root / ".agent/rules.md"
    file.write_text("mine\n" + file.read_text())
    code, found = _doctor(capsys, *_args(scope, repo, "doctor"))
    assert code == ExitCode.OK
    assert "agentkit.drift" not in [f["code"] for f in found]


@pytest.mark.parametrize("scope", SCOPES)
def test_s7_2_1_conflict(home, repo, which, capsys, scope):
    root = _root(scope, home, repo)
    (root / ".agent").mkdir()
    (root / ".agent/one.md").write_text("mine\n")
    code, found = _doctor(capsys, *_args(scope, repo, "doctor"))
    assert code == 1
    (finding,) = _for(found, ".agent/one.md")
    assert finding["code"] == "agentkit.conflict"
    assert finding["severity"] == "error"


@pytest.mark.parametrize("scope", SCOPES)
def test_s7_2_1_missing(home, repo, which, capsys, scope):
    root = _root(scope, home, repo)
    assert run(app, _args(scope, repo, "apply")) == ExitCode.OK
    (root / ".agent/one.md").unlink()
    code, found = _doctor(capsys, *_args(scope, repo, "doctor"))
    assert code == 1
    (finding,) = _for(found, ".agent/one.md")
    assert finding["code"] == "agentkit.missing"
    assert finding["severity"] == "error"


def test_s7_2_1_existing_errors_keep_exit_codes(home, which, capsys):
    which.add("jq")
    code, found = _doctor(capsys, "global", "doctor")
    assert code == 1
    assert {f["code"]: f["severity"] for f in found}["agentkit.jq-missing"] == "error"
    which.clear()
    which.update({"gitleaks", "codex"})
    code, found = _doctor(capsys, "global", "doctor")
    assert code == ExitCode.OK
    severities = {f["code"]: f["severity"] for f in found}
    assert severities["agentkit.gitleaks-missing"] == "warning"
    assert severities["agentkit.agent-missing"] == "warning"


@pytest.mark.parametrize(
    ("scope", "path"), [("global", ".claude/CLAUDE.md"), ("repo", "AGENTS.md")]
)
def test_s7_2_1_malformed_markers(home, repo, which, capsys, scope, path):
    root = _root(scope, home, repo)
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text("<!-- BEGIN rn-forge agentkit -->\nx\n")
    code, found = _doctor(capsys, *_args(scope, repo, "doctor"))
    assert code == 1
    by_code = {f["code"]: f for f in found}
    assert by_code["agentkit.block-malformed"]["severity"] == "error"
    assert by_code["agentkit.block-malformed"]["message"].startswith(f"{path}: ")
    review = by_code["review.block-malformed"]
    assert review["severity"] == "info"
    assert review["path"] == path
    assert review["line"] == 1
    assert review["message"] == (
        f"agentkit's block markers are malformed; run agentkit {scope} doctor"
    )
    assert "agentkit.out-of-date" not in by_code


def test_s7_2_1_suggestion_rows(home, repo, which, capsys):
    (repo / "CLAUDE.md").write_text("# Claude\n\nNotes.\n")
    code, found = _doctor(capsys, "repo", "doctor", "--path", str(repo))
    assert code == ExitCode.OK
    (finding,) = [f for f in found if f["code"] == "review.claude-import-missing"]
    assert finding["severity"] == "info"
    assert finding["path"] == "CLAUDE.md"
    assert finding["line"] == 1
    capsys.readouterr()
    run(app, ["repo", "doctor", "--path", str(repo)])
    assert (
        "info CLAUDE.md:1 review.claude-import-missing "
        "CLAUDE.md does not import @AGENTS.md"
    ) in capsys.readouterr().out.splitlines()


def test_s7_2_1_text_orders_errors_before_warnings(home, which, capsys):
    which.add("codex")
    assert run(app, ["global", "apply"]) == ExitCode.OK
    (home / ".agent/one.md").write_text("edited\n")
    capsys.readouterr()
    assert run(app, ["global", "doctor"]) == 1
    kinds = [
        line.split(" ", 1)[0]
        for line in capsys.readouterr().out.splitlines()
        if line.startswith(("error ", "warning "))
    ]
    assert "error" in kinds
    assert "warning" in kinds
    assert kinds == sorted(kinds, key=("error", "warning").index)


def test_s7_2_1_diff_out_of_date(home, which, capsys):
    capsys.readouterr()
    assert run(app, ["global", "doctor", "--diff"]) == ExitCode.OK
    lines = capsys.readouterr().out.splitlines()
    assert "+++ .agent/one.md" in lines
    first_warning = next(
        i for i, line in enumerate(lines) if line.startswith("warning ")
    )
    assert first_warning < lines.index("--- .agent/one.md")
    assert not any(line.startswith("# drift:") for line in lines)


@pytest.mark.parametrize("scope", SCOPES)
def test_s7_2_1_diff_drift(home, repo, which, capsys, scope):
    root = _root(scope, home, repo)
    assert run(app, _args(scope, repo, "apply")) == ExitCode.OK
    (root / ".agent/one.md").write_text("edited\n")
    capsys.readouterr()
    assert run(app, _args(scope, repo, "doctor", "--diff")) == 1
    lines = capsys.readouterr().out.splitlines()
    marker = (
        f"# drift: agentkit {scope} apply overwrites this edit "
        "if you answer y (or --force .agent/one.md)"
    )
    assert lines[lines.index(marker) + 1] == "--- .agent/one.md"
    assert "-edited" in lines
    assert "+one" in lines


def test_s7_2_1_drift_without_diff_prints_no_diff(home, which, capsys):
    assert run(app, ["global", "apply"]) == ExitCode.OK
    (home / ".agent/one.md").write_text("edited\n")
    capsys.readouterr()
    assert run(app, ["global", "doctor"]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert not any(line.startswith(("---", "+++", "# drift:")) for line in lines)


def test_s7_2_1_json_ignores_diff(home, which, capsys):
    capsys.readouterr()
    run(app, ["--json", "global", "doctor", "--diff"])
    assert list(json.loads(capsys.readouterr().out)) == ["findings"]


def test_s7_2_1_doctor_writes_nothing(home, which):
    assert run(app, ["global", "apply"]) == ExitCode.OK
    (home / ".agent/one.md").write_text("edited\n")
    before = _tree(home)
    run(app, ["global", "doctor", "--diff"])
    assert _tree(home) == before


def test_s7_2_1_finding_text_shapes():
    path_only = Finding("x.code", Severity.WARNING, "msg", path="a/b.md")
    bare = Finding("x.code", Severity.ERROR, "msg")
    assert finding_text(path_only) == "warning a/b.md x.code msg"
    assert finding_text(bare) == "error x.code msg"
