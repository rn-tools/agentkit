import re
from importlib.metadata import version

from rn_forge.cli import ExitCode, run

from rn_forge.agentkit.main import app, main


def test_version_flag_prints_the_package_version(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["agentkit", "--version"])
    assert main() == ExitCode.OK
    assert capsys.readouterr().out == f"{version('agentkit')}\n"


def test_the_declared_app_exposes_the_declared_commands(capsys):
    assert run(app, ["global", "apply", "--help"]) == ExitCode.OK
    assert "--dry-run" in re.sub(r"\x1b\[[0-9;]*m", "", capsys.readouterr().out)
    assert run(app, ["global", "doctor", "--help"]) == ExitCode.OK
    assert "--diff" in re.sub(r"\x1b\[[0-9;]*m", "", capsys.readouterr().out)
    assert run(app, ["repo", "doctor", "--help"]) == ExitCode.OK
    text = re.sub(r"\x1b\[[0-9;]*m", "", capsys.readouterr().out)
    assert "--path" in text
    assert "--diff" in text


def test_an_unknown_command_is_a_usage_error():
    assert run(app, ["nope"]) == ExitCode.USAGE


def test_a_missing_argument_is_a_usage_error():
    assert run(app, ["repo", "apply", "--path"]) == ExitCode.USAGE
