"""Tests do pygrit — descoberta automática de casos de teste.

Roda com pytest (dev-only):  python -m pytest tests -q
"""

from __future__ import annotations

from pygrit.all_tests import discover


def test_discovers_test_functions_in_test_modules(tmp_path):
    (tmp_path / "test_foo.py").write_text(
        "def test_bar() -> None:\n    assert True\n", encoding="utf-8"
    )

    cases = discover(root=tmp_path)

    assert len(cases) == 1
    assert cases[0].__name__ == "test_bar"


def test_ignores_non_test_modules(tmp_path):
    (tmp_path / "helper.py").write_text(
        "def not_a_test() -> None:\n    pass\n", encoding="utf-8"
    )

    cases = discover(root=tmp_path)

    assert len(cases) == 0


def test_skips_broken_module_but_still_discovers_valid_ones(tmp_path):
    """Um módulo que falha ao importar (sintaxe/dependência) não deve travar
    a descoberta: os testes válidos de outros arquivos são encontrados."""
    (tmp_path / "test_good.py").write_text(
        "def test_ok() -> None:\n    assert True\n", encoding="utf-8"
    )
    (tmp_path / "test_broken.py").write_text(
        "import modulo_inexistente_xyz\n", encoding="utf-8"
    )

    cases = discover(root=tmp_path)

    names = [c.__name__ for c in cases]
    assert "test_ok" in names
    assert len(cases) == 1
