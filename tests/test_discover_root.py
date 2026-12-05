"""Contrato de ``root`` em ``discover()`` (issue #19).

Antes, um ``root`` que era um arquivo era aceito pela assinatura e devolvia
``[]`` em silêncio: nenhum erro, nenhum caso, ``on_skip`` nunca chamado.
"""

from __future__ import annotations

import pytest

from pygrit.all_tests import discover


def test_file_root_discovers_its_cases(tmp_path):
    module = tmp_path / "test_single.py"
    module.write_text(
        "def test_one():\n"
        "    pass\n"
        "\n"
        "def test_two():\n"
        "    pass\n",
        encoding="utf-8",
    )
    cases = discover(module)
    assert [case.__name__ for case in cases] == ["test_one", "test_two"]


def test_file_root_matches_the_same_cases_as_its_directory(tmp_path):
    (tmp_path / "test_only.py").write_text(
        "def test_alpha():\n    pass\n", encoding="utf-8"
    )
    from_file = [case.__name__ for case in discover(tmp_path / "test_only.py")]
    from_dir = [case.__name__ for case in discover(tmp_path)]
    assert from_file == from_dir == ["test_alpha"]


def test_file_root_skips_broken_module_and_reports_it(tmp_path):
    module = tmp_path / "test_broken.py"
    module.write_text("def test_x(:\n    pass\n", encoding="utf-8")
    skipped: list[tuple] = []
    cases = discover(module, on_skip=lambda path, exc: skipped.append((path, exc)))
    assert cases == []
    assert len(skipped) == 1
    assert skipped[0][0] == module


def test_missing_root_raises_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        discover(tmp_path / "nao-existe")


def test_non_python_file_root_raises_value_error(tmp_path):
    other = tmp_path / "README.md"
    other.write_text("# nada\n", encoding="utf-8")
    with pytest.raises(ValueError):
        discover(other)


def test_directory_root_still_ignores_underscore_files(tmp_path):
    (tmp_path / "_test_private.py").write_text(
        "def test_hidden():\n    pass\n", encoding="utf-8"
    )
    (tmp_path / "test_public.py").write_text(
        "def test_visible():\n    pass\n", encoding="utf-8"
    )
    assert [case.__name__ for case in discover(tmp_path)] == ["test_visible"]
