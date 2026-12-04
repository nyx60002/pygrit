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


def test_discovers_class_methods(tmp_path):
    """Métodos de classes ``test_*`` são descobertos como casos próprios,
    nomeados ``Classe.metodo`` (conforme README/docstring)."""
    (tmp_path / "test_cls.py").write_text(
        "class TestStuff:\n"
        "    def test_one(self) -> None:\n"
        "        assert True\n"
        "    def test_two(self) -> None:\n"
        "        assert True\n",
        encoding="utf-8",
    )

    cases = discover(root=tmp_path)

    assert sorted(c.__name__ for c in cases) == ["TestStuff.test_one", "TestStuff.test_two"]


def test_discovered_class_cases_pass_through_lab(tmp_path):
    """O caso descoberto de uma classe de teste é executável no TestLab."""
    (tmp_path / "test_cls.py").write_text(
        "class TestStuff:\n"
        "    def test_ok(self) -> None:\n"
        "        assert True\n",
        encoding="utf-8",
    )

    cases = discover(root=tmp_path)
    from pygrit.test_lab.lab import TestLab

    summary = TestLab(cases).run()

    assert summary.passed == 1
    assert summary.exit_code == 0


def test_async_function_is_actually_awaited(tmp_path):
    """Um teste async é realmente executado (aguardado), não só 'passado'."""
    from pygrit.test_lab.lab import TestLab

    out = tmp_path / "side_effect.txt"
    (tmp_path / "test_async.py").write_text(
        "import pathlib\n"
        "async def test_async_side_effect() -> None:\n"
        f"    pathlib.Path({str(out)!r}).write_text('done')\n",
        encoding="utf-8",
    )

    summary = TestLab(discover(root=tmp_path)).run()

    assert summary.passed == 1
    assert out.exists() and out.read_text() == "done"


def test_async_class_method_is_actually_awaited(tmp_path):
    """Método async de classe de teste é executado e aguardado."""
    from pygrit.test_lab.lab import TestLab

    out = tmp_path / "side_effect2.txt"
    (tmp_path / "test_async_cls.py").write_text(
        "import pathlib\n"
        "class TestAsync:\n"
        "    async def test_ok(self) -> None:\n"
        f"        pathlib.Path({str(out)!r}).write_text('done')\n",
        encoding="utf-8",
    )

    summary = TestLab(discover(root=tmp_path)).run()

    assert summary.passed == 1
    assert out.exists() and out.read_text() == "done"
