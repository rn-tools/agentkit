import os
import subprocess
import sys
from pathlib import Path

from rn_forge.cli import CliSurface, LogLevel
from rn_forge.commons.fs.documents import DocumentUtils

from rn_forge.agentkit.main import DECLARATION


def _run(repo: Path, home: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "HOME": str(home), "RNF_HOME": str(home / ".rn-forge")}
    env.pop("VIRTUAL_ENV", None)
    code = "import sys; from rn_forge.agentkit.main import main; sys.exit(main())"
    return subprocess.run(
        [sys.executable, "-c", code, *args],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _setup(tmp_path: Path) -> tuple[Path, Path]:
    home = tmp_path / "home"
    home.mkdir()
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    return repo, home


def test_s7_3_3_ordinary_commands_print_no_log_lines(tmp_path):
    repo, home = _setup(tmp_path)
    result = _run(repo, home, "review", "--scope", "repo")
    assert result.returncode == 0
    assert result.stderr == ""


def test_s7_3_3_log_level_flag_restores_log_lines(tmp_path):
    repo, home = _setup(tmp_path)
    result = _run(repo, home, "--log-level", "info", "review", "--scope", "repo")
    assert result.returncode == 0
    assert result.stderr != ""


def test_s7_3_3_the_packaged_declaration_defaults_to_warning():
    surface = CliSurface.load(DocumentUtils.read(DECLARATION))
    assert surface.default_log_level is LogLevel.WARNING
