"""Fronteiras do runner: diretório misto, vazio, aninhado e com falhas (#2).

O teste de fronteira cobre o caminho completo ``discover`` -> ``TestLab`` ->
``main``, que é onde um erro de contagem passaria despercebido: os testes
unitários existentes olham `discover` e `TestLab` separadamente.
"""

from __future__ import annotations

from pygrit.scripts.runner import main


def _write(path, name: str, source: str) -> None:
    path.mkdir(parents=True, exist_ok=True)
    (path / name).write_text(source, encoding="utf-8")


def test_mixed_directory_reports_counts_and_exit_code(tmp_path, capsys):
    """Duas passam, uma falha: o resumo e o exit code precisam bater."""
    _write(
        tmp_path,
        "test_mixed.py",
        "def test_one():\n"
        "    assert True\n"
        "\n"
        "def test_two():\n"
        "    assert True\n"
        "\n"
        "def test_three():\n"
        "    assert False, 'expected failure'\n",
    )

    code = main([str(tmp_path)])
    out = capsys.readouterr().out

    assert code == 1
    assert "2 passed, 1 failed (exit 1)" in out
    assert "FAILED test_three" in out
    assert out.count("FAILED") == 1


def test_directory_with_only_passing_tests_exits_zero(tmp_path, capsys):
    _write(tmp_path, "test_ok.py", "def test_a():\n    pass\n\ndef test_b():\n    pass\n")

    assert main([str(tmp_path)]) == 0
    assert "2 passed, 0 failed (exit 0)" in capsys.readouterr().out


def test_empty_directory_runs_zero_cases_and_exits_zero(tmp_path, capsys):
    assert main([str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "0 passed, 0 failed (exit 0)" in out
    assert "FAILED" not in out


def test_nested_directories_are_discovered(tmp_path, capsys):
    _write(tmp_path / "level1" / "level2", "test_deep.py", "def test_deep():\n    pass\n")

    assert main([str(tmp_path)]) == 0
    assert "1 passed, 0 failed (exit 0)" in capsys.readouterr().out


def test_underscore_prefixed_file_is_ignored(tmp_path, capsys):
    _write(tmp_path, "test_public.py", "def test_visible():\n    pass\n")
    _write(tmp_path, "_test_private.py", "def test_hidden():\n    assert False\n")

    assert main([str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "1 passed, 0 failed (exit 0)" in out
    assert "hidden" not in out


def test_class_methods_are_counted_like_functions(tmp_path, capsys):
    _write(
        tmp_path,
        "test_classes.py",
        "class Suite:\n"
        "    def test_ok(self):\n"
        "        assert True\n"
        "    def test_bad(self):\n"
        "        assert False\n"
        "\n"
        "def test_function():\n"
        "    pass\n",
    )

    assert main([str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "2 passed, 1 failed (exit 1)" in out
    assert "FAILED Suite.test_bad" in out


def test_empty_argv_uses_the_current_directory(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _write(tmp_path, "test_here.py", "def test_here():\n    pass\n")

    assert main([]) == 0
    assert "1 passed, 0 failed (exit 0)" in capsys.readouterr().out


def test_none_argv_reads_sys_argv(tmp_path, monkeypatch, capsys):
    """``main(None)`` usa ``sys.argv[1:]``; aqui apontamos para um diretório."""
    monkeypatch.chdir(tmp_path)
    _write(tmp_path, "test_here.py", "def test_here():\n    pass\n")
    monkeypatch.setattr("sys.argv", ["pygrit", str(tmp_path)])

    assert main(None) == 0
    assert "1 passed, 0 failed (exit 0)" in capsys.readouterr().out
