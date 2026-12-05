"""O CLI não pode transformar argumento inválido em "0 passed, 0 failed"."""

from __future__ import annotations

import pytest

from pygrit.scripts.runner import main


def test_unknown_flag_is_rejected(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    code = main(["--bogus"])
    captured = capsys.readouterr()
    assert code == 2
    assert "unrecognized arguments: --bogus" in captured.err
    # Um resumo de execução nunca deve sair quando nenhum teste rodou.
    assert "passed, 0 failed" not in captured.out


def test_two_positionals_are_rejected(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "dir_a").mkdir()
    (tmp_path / "dir_b").mkdir()
    code = main(["dir_a", "dir_b"])
    captured = capsys.readouterr()
    assert code == 2
    assert "unrecognized arguments: dir_b" in captured.err
    assert "passed, 0 failed" not in captured.out


def test_missing_directory_is_an_error(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    code = main(["nao-existe"])
    captured = capsys.readouterr()
    assert code == 2
    assert "não é um diretório" in captured.err
    assert "passed, 0 failed" not in captured.out


def test_root_argument_is_accepted(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_ok.py").write_text("def test_ok():\n    pass\n", encoding="utf-8")
    assert main(["tests"]) == 0
    assert "1 passed, 0 failed (exit 0)" in capsys.readouterr().out


def test_no_argument_defaults_to_cwd(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "test_ok.py").write_text("def test_ok():\n    pass\n", encoding="utf-8")
    assert main([]) == 0
    assert "1 passed, 0 failed (exit 0)" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [["-h"], ["--help"]])
def test_help_exits_zero(tmp_path, monkeypatch, capsys, argv):
    monkeypatch.chdir(tmp_path)
    assert main(argv) == 0
    assert "usage: pygrit" in capsys.readouterr().out
