import pytest
from rn_forge.commons.exceptions import AppException

from rn_forge.agentkit import operations
from rn_forge.agentkit.operations import run_apply, run_remove
from rn_forge.agentkit.targets import Agent, Scope, resolve_target


@pytest.fixture
def target(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    rnf = home / ".rn-forge"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("RNF_HOME", str(rnf))
    return resolve_target(
        Scope.MACHINE, repo=None, cwd=tmp_path, home=home, rnf_home=rnf
    )


def test_s7_3_2_apply_clears_staging(target):
    run_apply(target, list(Agent))
    assert target.state_path.exists()
    assert not target.staging_dir.exists()


def test_s7_3_2_dry_run_leaves_no_staging(target):
    run_apply(target, list(Agent), dry_run=True)
    assert not target.staging_dir.exists()


def test_s7_3_2_remove_clears_staging(target):
    run_apply(target, list(Agent))
    run_remove(target)
    assert not target.staging_dir.exists()


def test_s7_3_2_failed_apply_keeps_staging(target, monkeypatch):
    def boom(path):
        raise OSError("boom")

    monkeypatch.setattr(operations, "make_executable", boom)
    with pytest.raises(AppException):
        run_apply(target, list(Agent))
    assert target.staging_dir.exists()
