"""Descoberta automática de casos de teste a partir de módulos ``test_*.py``.

Zero dependências: usa apenas a biblioteca padrão (importlib, inspect,
Path.rglob).

Exemplo:

    from pygrit.all_tests import discover

    casos = discover("tests")  # lista de callables
    for caso in casos:
        caso()
"""

from __future__ import annotations

import importlib.util
import inspect
import sys
from collections.abc import Callable
from pathlib import Path

# --------------------------------------------------------------------------- #
# Constantes
# --------------------------------------------------------------------------- #
MODULE_PREFIX = "pygrit_discovered_"
TEST_METHOD_PREFIX = "test_"


# --------------------------------------------------------------------------- #
# Importação de um módulo a partir de um arquivo
# --------------------------------------------------------------------------- #
def _import_module(path: Path):
    """Importa um arquivo ``path`` como um módulo sem depender do sys.path."""
    module_name = f"{MODULE_PREFIX}{path.stem}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:  # pragma: no cover - impossível
        raise ImportError(f"não foi possível carregar o módulo: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


async def _maybe_await(value: object) -> object:
    if inspect.isawaitable(value):
        return await value
    return value


def _requires_init_args(cls: type) -> bool:
    try:
        sig = inspect.signature(cls)
    except (TypeError, ValueError):
        return False
    return any(
        p.default is inspect.Parameter.empty
        and p.kind
        in (
            inspect.Parameter.POSITIONAL_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY,
        )
        for p in sig.parameters.values()
    )


def _class_case(cls: type, method_name: str) -> Callable[[], object]:
    """Cria um caso executável para um método de instância: instancia a classe,
    chama setUp (se existir), o método e tearDown (se existir, garantindo que
    roda mesmo se o teste falhar). Suporta hooks async. Nome: ``Classe.metodo``."""
    test = getattr(cls, method_name)
    setUp = getattr(cls, "setUp", None)
    tearDown = getattr(cls, "tearDown", None)
    needs_loop = (
        inspect.iscoroutinefunction(test)
        or (setUp is not None and inspect.iscoroutinefunction(setUp))
        or (tearDown is not None and inspect.iscoroutinefunction(tearDown))
    )

    if needs_loop:
        async def case_async() -> object:
            instance = cls()
            try:
                if setUp is not None:
                    await _maybe_await(instance.setUp())
                return await _maybe_await(getattr(instance, method_name)())
            finally:
                if tearDown is not None:
                    await _maybe_await(instance.tearDown())
        case = case_async
    else:
        def case_sync() -> object:
            instance = cls()
            try:
                if setUp is not None:
                    setUp(instance)
                return getattr(instance, method_name)()
            finally:
                if tearDown is not None:
                    tearDown(instance)
        case = case_sync

    case.__name__ = f"{cls.__name__}.{method_name}"
    case.__qualname__ = case.__name__
    return case


# --------------------------------------------------------------------------- #
# API pública
# --------------------------------------------------------------------------- #
def discover(
    root: str | Path = ".",
    pattern: str = "test_*.py",
    on_skip: Callable[[Path, BaseException], None] | None = None,
) -> list:
    """Descobre casos de teste num diretório.

    Retorna uma lista de *callables* coletados de:

    * funções e métodos cujo nome começa com ``test_``;
    * métodos de classes cujo nome começa com ``test_`` (cada um vira um
      caso próprio, instanciando a classe).

    Arquivos que começam com um underscore (``_``) são ignorados, assim
    como módulos sem casos. Um módulo que falha ao importar (sintaxe ou
    dependência ausente) é ignorado: não deve travar a descoberta dos demais.
    Quando ``on_skip`` é fornecido, recebe ``(path, exc)`` para cada módulo
    ignorado, permitindo relatar falhas de importação sem alterar a descoberta.
    """
    root = Path(root)
    cases: list = []

    for path in sorted(root.rglob(pattern)):
        if path.name.startswith("_"):
            continue

        try:
            module = _import_module(path)
        except Exception as exc:  # noqa: BLE001 - módulo quebrado não pode travar a descoberta
            # Módulo quebrado: ignora e segue para os demais (um arquivo com
            # erro não pode impedir a descoberta do resto), mas avisa quem
            # pediu para ser avisado (issue #10).
            if on_skip is not None:
                on_skip(path, exc)
            continue

        for name, obj in sorted(vars(module).items()):
            if name.startswith("_"):
                continue

            if (
                inspect.isfunction(obj)
                and name.startswith(TEST_METHOD_PREFIX)
                and obj.__module__ == module.__name__
            ):
                cases.append(obj)
            elif inspect.isclass(obj) and obj.__module__ == module.__name__:
                test_methods = [
                    meth_name
                    for meth_name in sorted(vars(obj))
                    if meth_name.startswith(TEST_METHOD_PREFIX)
                    and callable(getattr(obj, meth_name))
                ]
                if not test_methods:
                    continue
                if _requires_init_args(obj):
                    if on_skip is not None:
                        on_skip(
                            path,
                            TypeError(
                                f"Classe {obj.__name__} requer argumentos no construtor (__init__) e foi ignorada."
                            ),
                        )
                    continue
                for meth_name in test_methods:
                    cases.append(_class_case(obj, meth_name))

    return cases
