"""The installed console command must run the same CLI as the module."""
import importlib.metadata
import subprocess


def test_installed_console_script_runs_tests(tmp_path):
    entrypoints = importlib.metadata.distribution("pygrit").entry_points
    command = next(ep for ep in entrypoints if ep.group == "console_scripts" and ep.name == "pygrit")
    assert command.value == "pygrit.scripts.runner:main"
    (tmp_path / "test_sample.py").write_text("def test_ok():\n    pass\n", encoding="utf-8")
    result = subprocess.run(["pygrit", str(tmp_path)], capture_output=True, text=True, timeout=10)
    assert result.returncode == 0
    assert "1 passed, 0 failed" in result.stdout


def test_cli_rejects_unknown_flag(capsys):
    from pygrit.scripts.runner import main

    code = main(["--bogus"])
    captured = capsys.readouterr()
    assert code == 2
    assert "0 passed" not in captured.out
    assert "unrecognized arguments: --bogus" in captured.err


def test_cli_rejects_extra_positional_arguments(capsys):
    from pygrit.scripts.runner import main

    code = main(["dir_a", "dir_b"])
    captured = capsys.readouterr()
    assert code == 2
    assert "0 passed" not in captured.out
    assert "unrecognized arguments: dir_b" in captured.err


def test_cli_defaults_to_dot_and_accepts_single_dir(tmp_path, monkeypatch, capsys):
    from pygrit.scripts.runner import main

    (tmp_path / "test_ok.py").write_text("def test_pass():\n    pass\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert main([]) == 0
    assert "1 passed, 0 failed" in capsys.readouterr().out
    assert main([str(tmp_path)]) == 0
    assert "1 passed, 0 failed" in capsys.readouterr().out
