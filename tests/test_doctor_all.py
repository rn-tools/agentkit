import hashlib
import json
import re
import subprocess

import pytest
from rn_forge.cli import CliSurface, ExitCode, run
from rn_forge.commons.findings import Finding, Severity
from rn_forge.commons.fs.blocks import ManagedBlock
from rn_forge.commons.fs.documents import DocumentUtils
from rn_forge.commons.generation import Artifact, ArtifactKind
from rn_forge.tooling.install import ToolHome
from rn_forge.tooling.install import doctor as lifecycle_doctor

from rn_forge.agentkit import adapters, commands
from rn_forge.agentkit import findings as findings_module
from rn_forge.agentkit.cutover import check_v0
from rn_forge.agentkit.main import DECLARATION, app
from rn_forge.agentkit.product import PRODUCT, check_share_dir

ARTIFACTS = [
    Artifact(".agent/one.md", ArtifactKind.MANAGED, "one\n"),
    Artifact(
        ".agent/rules.md",
        ArtifactKind.BLOCK,
        "rule\n",
        ManagedBlock("rn-forge agentkit", comment="<!--"),
    ),
]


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
    """Stub `shutil.which`; the returned set holds the missing programs."""
    missing: set[str] = set()
    monkeypatch.setattr(
        findings_module.shutil,
        "which",
        lambda name: None if name in missing else f"/usr/bin/{name}",
    )
    return missing


@pytest.fixture
def own(monkeypatch):
    """Stub the self section; the list it returns is the findings it reports."""
    found: list[Finding] = []
    monkeypatch.setattr(commands, "lifecycle_doctor", lambda product: list(found))
    return found


def _tree(path):
    digest = hashlib.sha256()
    for file in sorted(p for p in path.rglob("*") if p.is_file()):
        digest.update(str(file.relative_to(path)).encode())
        digest.update(file.read_bytes())
    return digest.hexdigest()


def _lines(capsys):
    return capsys.readouterr().out.splitlines()


def _warnings(word):
    return [
        f"warning {path} agentkit.out-of-date out of date; run agentkit {word} apply"
        for path in (".agent/one.md", ".agent/rules.md")
    ]


def _json(capsys, *args):
    capsys.readouterr()
    code = run(app, ["--json", *args])
    return code, json.loads(capsys.readouterr().out)


def _apply_both(repo):
    assert run(app, ["global", "apply"]) == ExitCode.OK
    assert run(app, ["repo", "apply", "--path", str(repo)]) == ExitCode.OK


def test_s7_2_2_sections_and_headings(home, repo, which, own, monkeypatch, capsys):
    monkeypatch.chdir(repo)
    root = str(repo.resolve())
    capsys.readouterr()
    assert run(app, ["doctor"]) == ExitCode.OK
    assert _lines(capsys) == [
        "self",
        "no findings",
        "global",
        *_warnings("global"),
        f"repo {root}",
        *_warnings("repo"),
        "warning CLAUDE.md agentkit.out-of-date out of date; run agentkit repo apply",
        "warning .gitignore agentkit.out-of-date out of date; run agentkit repo apply",
    ]


def test_s7_2_2_clean(home, repo, which, own, monkeypatch, capsys):
    monkeypatch.chdir(repo)
    root = str(repo.resolve())
    _apply_both(repo)
    capsys.readouterr()
    assert run(app, ["doctor"]) == ExitCode.OK
    assert capsys.readouterr().out == (
        f"self\nno findings\nglobal\nno findings\nrepo {root}\nno findings\n"
    )


def test_s7_2_2_repo_section_skipped_outside_a_repository(
    home, tmp_path, which, own, monkeypatch, capsys
):
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.chdir(outside)
    capsys.readouterr()
    assert run(app, ["doctor"]) == ExitCode.OK
    captured = capsys.readouterr()
    assert captured.out.splitlines() == [
        "self",
        "no findings",
        "global",
        *_warnings("global"),
    ]
    assert not any(line.startswith("repo") for line in captured.out.splitlines())
    assert "git repository" not in captured.err


def test_s7_2_2_json_sections(home, repo, tmp_path, which, own, monkeypatch, capsys):
    monkeypatch.chdir(repo)
    root = str(repo.resolve())
    code, data = _json(capsys, "doctor")
    assert code == ExitCode.OK
    assert list(data) == ["sections"]
    sections = data["sections"]
    assert [s["name"] for s in sections] == ["self", "global", "repo"]
    assert sections[2]["root"] == root
    assert "root" not in sections[0]
    assert "root" not in sections[1]
    assert sections[0]["findings"] == []
    _, alone = _json(capsys, "global", "doctor")
    assert sections[1]["findings"] == alone["findings"]
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.chdir(outside)
    _, data = _json(capsys, "doctor")
    assert [s["name"] for s in data["sections"]] == ["self", "global"]


def test_s7_2_2_json_ignores_diff(home, repo, which, own, monkeypatch, capsys):
    monkeypatch.chdir(repo)
    _, plain = _json(capsys, "doctor")
    capsys.readouterr()
    assert run(app, ["--json", "doctor", "--diff"]) == ExitCode.OK
    data = json.loads(capsys.readouterr().out)
    assert list(data) == ["sections"]
    assert [sorted(s) for s in data["sections"]] == [
        sorted(s) for s in plain["sections"]
    ]
    assert sorted(data["sections"][2]) == ["findings", "name", "root"]


def test_s7_2_2_exit_code_counts_errors_across_sections(
    home, repo, which, own, monkeypatch, capsys
):
    monkeypatch.chdir(repo)
    root = str(repo.resolve())
    own.append(Finding("x.err", Severity.ERROR, "boom"))
    which.add("jq")
    capsys.readouterr()
    assert run(app, ["doctor"]) == 1
    captured = capsys.readouterr()
    lines = captured.out.splitlines()
    for heading in ("self", "global", f"repo {root}"):
        assert heading in lines
    assert "error x.err boom" in lines
    assert "2 error finding(s)" in captured.out + captured.err


def test_s7_2_2_error_in_the_repo_section_alone(
    home, repo, which, own, monkeypatch, capsys
):
    monkeypatch.chdir(repo)
    root = str(repo.resolve())
    _apply_both(repo)
    (repo / ".agent/one.md").write_text("edited\n")
    capsys.readouterr()
    assert run(app, ["doctor"]) == 1
    captured = capsys.readouterr()
    lines = captured.out.splitlines()
    drift = next(i for i, line in enumerate(lines) if "agentkit.drift" in line)
    assert drift > lines.index(f"repo {root}")
    assert "1 error finding(s)" in captured.out + captured.err


def test_s7_2_2_warnings_and_info_exit_ok(home, repo, which, own, monkeypatch):
    monkeypatch.chdir(repo)
    which.add("gitleaks")
    own.append(Finding("x.note", Severity.INFO, "fyi"))
    assert run(app, ["doctor"]) == ExitCode.OK


def test_s7_2_2_diff_goes_after_each_sections_rows(
    home, repo, which, own, monkeypatch, capsys
):
    monkeypatch.chdir(repo)
    root = str(repo.resolve())
    capsys.readouterr()
    assert run(app, ["doctor", "--diff"]) == ExitCode.OK
    lines = _lines(capsys)
    plus = [i for i, line in enumerate(lines) if line == "+++ .agent/one.md"]
    assert len(plus) == 2
    glob, repo_at = lines.index("global"), lines.index(f"repo {root}")
    assert glob < plus[0] < repo_at < plus[1]
    first_minus = lines.index("--- .agent/one.md")
    assert all(lines.index(w) < first_minus for w in _warnings("global"))


def test_s7_2_2_agent_passes_through(home, repo, which, own, monkeypatch, capsys):
    monkeypatch.chdir(repo)
    which.add("codex")

    def codes(*args):
        _, data = _json(capsys, "doctor", *args)
        section = next(s for s in data["sections"] if s["name"] == "global")
        return [f["code"] for f in section["findings"]]

    assert "agentkit.agent-missing" in codes()
    assert "agentkit.agent-missing" not in codes("--agent", "claude")


def test_s7_2_2_global_section_carries_the_machine_findings(
    home, repo, which, own, monkeypatch, capsys
):
    monkeypatch.chdir(repo)
    which.update({"jq", "gitleaks", "claude"})
    _, data = _json(capsys, "doctor")
    by_name = {s["name"]: s["findings"] for s in data["sections"]}
    severities = {f["code"]: f["severity"] for f in by_name["global"]}
    assert severities["agentkit.jq-missing"] == "error"
    assert severities["agentkit.gitleaks-missing"] == "warning"
    assert severities["agentkit.agent-missing"] == "warning"
    machine = {"agentkit.jq-missing", "agentkit.gitleaks-missing"}
    machine.add("agentkit.agent-missing")
    assert machine.isdisjoint(f["code"] for f in by_name["repo"])


def test_s7_2_2_self_doctor_is_install_only(home, which):
    which.update({"jq", "gitleaks", "claude"})
    found = lifecycle_doctor(PRODUCT, home=ToolHome("agentkit", home / ".rn-forge"))
    machine = {"agentkit.jq-missing", "agentkit.gitleaks-missing"}
    machine.add("agentkit.agent-missing")
    assert machine.isdisjoint(f.code for f in found)


def test_s7_2_2_self_checks_are_share_dir_and_v0():
    assert PRODUCT.checks() == (check_share_dir, check_v0)


def test_s7_2_2_root_calls_the_lifecycle_doctor_with_the_product(
    home, repo, which, monkeypatch
):
    monkeypatch.chdir(repo)
    seen = []

    def spy(product):
        seen.append(product)
        return []

    monkeypatch.setattr(commands, "lifecycle_doctor", spy)
    assert run(app, ["doctor"]) == ExitCode.OK
    assert len(seen) == 1
    assert seen[0] is PRODUCT


def test_s7_2_2_doctor_writes_nothing(home, repo, which, own, monkeypatch):
    monkeypatch.chdir(repo)
    before = (_tree(home), _tree(repo))
    assert run(app, ["doctor", "--diff"]) == ExitCode.OK
    assert (_tree(home), _tree(repo)) == before


def test_s7_2_2_declaration_lists_doctor_before_global(capsys):
    surface = CliSurface.load(DocumentUtils.read(DECLARATION))
    assert tuple(c.name for c in surface.commands) == ("doctor", "global", "repo")
    capsys.readouterr()
    assert run(app, ["doctor", "--help"]) == ExitCode.OK
    text = re.sub(r"\x1b\[[0-9;]*m", "", capsys.readouterr().out)
    assert "--diff" in text
    assert "--agent" in text
