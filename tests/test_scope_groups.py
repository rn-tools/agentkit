import subprocess

import pytest
from rn_forge.cli import ExitCode, run
from rn_forge.commons.fs.state import StateStore
from rn_forge.commons.generation import StateEntry

from rn_forge.agentkit.main import app


@pytest.fixture
def home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("RNF_HOME", str(home / ".rn-forge"))
    return home


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / "repo"
    (repo / "sub").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    return repo


def _state(repo):
    return repo / ".rn-forge/agentkit/state.json"


def test_s7_1_1_repo_sync_from_a_subdirectory(home, repo, monkeypatch):
    monkeypatch.chdir(repo / "sub")
    assert run(app, ["repo", "sync"]) == ExitCode.OK
    assert _state(repo).is_file()


def test_s7_1_1_repo_sync_with_path(home, repo, tmp_path, monkeypatch):
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.chdir(outside)
    assert run(app, ["repo", "sync", "--path", str(repo / "sub")]) == ExitCode.OK
    assert _state(repo).is_file()


def test_s7_1_1_repo_remove_with_path(home, repo, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert run(app, ["repo", "sync", "--path", str(repo)]) == ExitCode.OK
    store = StateStore(_state(repo), entry_type=StateEntry)
    assert store.load()
    assert run(app, ["repo", "remove", "--path", str(repo)]) == ExitCode.OK
    assert store.load() == {}


def test_s7_1_1_repo_sync_outside_a_repository(home, tmp_path, monkeypatch, capsys):
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.chdir(outside)
    assert run(app, ["repo", "sync"]) != ExitCode.OK
    captured = capsys.readouterr()
    text = " ".join((captured.out + captured.err).split())
    assert "use --path, or agentkit global <verb> for your home configuration" in text


def test_s7_1_1_global_sync_and_remove(home):
    share = home / ".rn-forge/share/agentkit"
    assert run(app, ["global", "sync"]) == ExitCode.OK
    assert (share / "state.json").is_file()
    assert run(app, ["global", "remove", "--yes"]) == ExitCode.OK
    assert not share.exists()


@pytest.mark.parametrize(
    "args",
    [
        ["apply"],
        ["plan"],
        ["diff"],
        ["review"],
        ["remove"],
        ["migrate-v0"],
        ["global", "sync", "--scope", "repo"],
        ["repo", "sync", "--repo", "x"],
    ],
)
def test_s7_1_1_removed_forms_are_usage_errors(home, args):
    assert run(app, args) == ExitCode.USAGE


@pytest.mark.parametrize("group", ["global", "repo"])
def test_s7_1_1_group_help_lists_sync_and_remove(home, group, capsys):
    assert run(app, [group, "--help"]) == ExitCode.OK
    out = capsys.readouterr().out
    assert "sync" in out
    assert "remove" in out
