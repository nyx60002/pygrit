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


def test_discover_reports_skipped_module_via_callback(tmp_path):
    """Issue #10: módulos ignorados devem ser notificados via on_skip."""
    (tmp_path / "test_good.py").write_text(
        "def test_ok() -> None:\n    assert True\n", encoding="utf-8"
    )
    (tmp_path / "test_broken.py").write_text(
        "import modulo_inexistente_xyz\n", encoding="utf-8"
    )
    skipped = []

    cases = discover(root=tmp_path, on_skip=lambda path, exc: skipped.append((path, exc)))

    assert [c.__name__ for c in cases] == ["test_ok"]
    assert len(skipped) == 1
    assert skipped[0][0].name == "test_broken.py"
    assert isinstance(skipped[0][1], ImportError)


def test_discover_reports_syntax_error_via_callback(tmp_path):
    (tmp_path / "test_good.py").write_text(
        "def test_ok() -> None:\n    assert True\n", encoding="utf-8"
    )
    (tmp_path / "test_broken.py").write_text("def test(:\n", encoding="utf-8")
    skipped = []

    cases = discover(root=tmp_path, on_skip=lambda path, exc: skipped.append((path, exc)))

    assert [c.__name__ for c in cases] == ["test_ok"]
    assert len(skipped) == 1
    assert skipped[0][0].name == "test_broken.py"
    assert isinstance(skipped[0][1], SyntaxError)


def test_discover_without_callback_keeps_current_behavior(tmp_path):
    (tmp_path / "test_good.py").write_text(
        "def test_ok() -> None:\n    assert True\n", encoding="utf-8"
    )
    (tmp_path / "test_broken.py").write_text(
        "import modulo_inexistente_xyz\n", encoding="utf-8"
    )

    cases = discover(root=tmp_path)

    assert [c.__name__ for c in cases] == ["test_ok"]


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


def test_class_setUp_teardown_run_per_test(tmp_path):
    """setUp/tearDown rodam em volta de CADA teste, na ordem certa."""
    from pygrit.test_lab.lab import TestLab

    log = tmp_path / "hooks.log"
    (tmp_path / "test_hooks.py").write_text(
        "class T:\n"
        "    def setUp(self):\n"
        f"        open({str(log)!r}, 'a').write('setUp;')\n"
        "    def test_a(self):\n"
        f"        open({str(log)!r}, 'a').write('a;')\n"
        "    def test_b(self):\n"
        f"        open({str(log)!r}, 'a').write('b;')\n"
        "    def tearDown(self):\n"
        f"        open({str(log)!r}, 'a').write('tearDown;')\n",
        encoding="utf-8",
    )

    summary = TestLab(discover(root=tmp_path)).run()

    assert summary.passed == 2
    assert log.read_text() == "setUp;a;tearDown;setUp;b;tearDown;"


def test_class_teardown_runs_even_when_test_fails(tmp_path):
    """tearDown roda mesmo se o teste levantar (limpeza garantida)."""
    from pygrit.test_lab.lab import TestLab

    log = tmp_path / "hooks.log"
    (tmp_path / "test_hooks2.py").write_text(
        "class T:\n"
        "    def setUp(self):\n"
        f"        open({str(log)!r}, 'a').write('setUp;')\n"
        "    def test_boom(self):\n"
        "        assert False\n"
        "    def tearDown(self):\n"
        f"        open({str(log)!r}, 'a').write('tearDown;')\n",
        encoding="utf-8",
    )

    summary = TestLab(discover(root=tmp_path)).run()

    assert summary.failed == 1
    assert log.read_text() == "setUp;tearDown;"


def test_async_test_with_sync_hooks(tmp_path):
    """Método async de classe com setUp/tearDown sync funciona na ordem certa."""
    from pygrit.test_lab.lab import TestLab

    log = tmp_path / "hooks.log"
    (tmp_path / "test_hooks3.py").write_text(
        "import asyncio\n"
        "class T:\n"
        "    def setUp(self):\n"
        f"        open({str(log)!r}, 'a').write('setUp;')\n"
        "    async def test_async(self):\n"
        "        await asyncio.sleep(0)\n"
        f"        open({str(log)!r}, 'a').write('test;')\n"
        "    def tearDown(self):\n"
        f"        open({str(log)!r}, 'a').write('tearDown;')\n",
        encoding="utf-8",
    )

    summary = TestLab(discover(root=tmp_path)).run()

    assert summary.passed == 1
    assert log.read_text() == "setUp;test;tearDown;"


def test_skips_test_class_requiring_constructor_args(tmp_path):
    target = tmp_path / "test_needs_args.py"
    target.write_text(
        "class NeedsArgs:\n"
        "    def __init__(self, value):\n"
        "        self.value = value\n"
        "    def test_ok(self):\n"
        "        assert True\n",
        encoding="utf-8",
    )

    skipped: list[tuple] = []
    cases = discover(tmp_path, on_skip=lambda p, e: skipped.append((p, e)))

    assert cases == []
    assert len(skipped) == 1
    assert skipped[0][0] == target
    assert "NeedsArgs" in str(skipped[0][1])
    assert "__init__" in str(skipped[0][1])
