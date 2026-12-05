"""TestLab — executa casos de teste sem dependências (apenas a biblioteca
padrão)."""

from __future__ import annotations

import asyncio
import inspect
import threading
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Callable


def _await_coroutine(coro: Any) -> Any:
    """Aguarda ``coro`` a partir de código síncrono.

    ``asyncio.run()`` levanta ``RuntimeError`` quando já existe um loop ativo
    (Jupyter, ASGI, qualquer framework async), e a corrotina nunca era
    aguardada — o caso virava "1 failed" com ``RuntimeWarning`` de corrotina
    não aguardada (issue #15).

    Estratégia: sem loop ativo, ``asyncio.run()`` como antes; com loop ativo, a
    corrotina roda em uma thread separada com loop próprio, então o loop de
    quem chamou não é tocado.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    outcome: list[Any] = []
    error: list[BaseException] = []

    def worker() -> None:
        try:
            outcome.append(asyncio.run(coro))
        except BaseException as exc:  # noqa: BLE001 - repassado ao chamador
            error.append(exc)

    thread = threading.Thread(target=worker, name="pygrit-await", daemon=True)
    thread.start()
    thread.join()
    if error:
        raise error[0]
    return outcome[0] if outcome else None


@dataclass
class Failure:
    """Representa um caso de teste que falhou."""

    name: str
    error: BaseException


@dataclass
class Summary:
    """Resumo do resultado da execução.

    Só ``results`` é entrada. ``passed``, ``failed`` e ``failures`` são
    derivados dele e não podem ser passados ao construtor: antes a assinatura
    aceitava esses campos e ``__post_init__`` os sobrescrevia, então
    ``Summary([], passed=5).passed`` era ``0`` — uma API que prometia algo que
    não fazia (issue #16). Tentar passá-los agora levanta ``TypeError``.
    """

    results: list[dict]
    passed: int = field(init=False, default=0)
    failed: int = field(init=False, default=0)
    failures: list[Failure] = field(init=False, default_factory=list)

    def __post_init__(self) -> None:
        missing = [i for i, result in enumerate(self.results) if "ok" not in result]
        if missing:
            raise ValueError(
                "cada item de results precisa da chave 'ok'; posições inválidas: "
                f"{missing}"
            )
        self.passed = sum(1 for r in self.results if r["ok"])
        self.failed = sum(1 for r in self.results if not r["ok"])
        self.failures = [
            Failure(r["name"], r["error"]) for r in self.results if not r["ok"]
        ]

    @property
    def text(self) -> str:
        return (
            f"pygrit: {self.passed} passed, {self.failed} failed "
            f"(exit {self.exit_code})"
        )

    @property
    def exit_code(self) -> int:
        return 0 if self.failed == 0 else 1


class TestLab:
    """Lab de testes: reúne casos e os executa.

    ``case`` pode ser uma função (ou método classmethod), uma instância
    de classe com ``__call__`` ou qualquer outro callable.
    """

    def __init__(self, cases: Iterable[Callable[..., Any]] | None = None) -> None:
        self.cases: list[Callable[..., Any]] = []
        if cases:
            self.add_cases(cases)

    def add(self, case: Callable[..., Any]) -> TestLab:
        """Adiciona um caso de teste."""
        self.cases.append(case)
        return self

    def add_cases(self, cases: Iterable[Callable[..., Any]]) -> TestLab:
        """Adiciona vários casos de teste."""
        self.cases.extend(cases)
        return self

    def run(self) -> Summary:
        """Executa todos os casos e retorna o resumo.

        Exceções comuns de um caso contam como falha e aparecem em
        ``Summary.failures``. ``KeyboardInterrupt`` e ``SystemExit`` são
        propagados: eles significam "pare o processo", não "este teste falhou".
        """
        results = []
        for case in self.cases:
            name = self._case_name(case)
            try:
                result = case()
                if inspect.isawaitable(result):
                    # Teste async: aguarda a corrotina (inclusive dentro de um
                    # loop já ativo, ver ``_await_coroutine``).
                    _await_coroutine(result)
            except (KeyboardInterrupt, SystemExit):
                # Interromper a suíte (Ctrl-C) e sair explicitamente do processo
                # (``sys.exit``) não são falhas de teste: propagam para quem
                # chamou ``run()`` (issue #11). Antes, ambos eram engolidos e
                # viravam "1 failed", o que impedia parar uma suíte travada.
                raise
            except BaseException as exc:  # nahr: teste pode lançar tudo
                results.append({"name": name, "ok": False, "error": exc})
            else:
                results.append({"name": name, "ok": True})
        return Summary(results)

    def _case_name(self, case: Callable[..., Any]) -> str:
        if inspect.isfunction(case):
            return case.__name__
        if inspect.isclass(case):
            return case.__name__
        # callable instance (e.g. objecto com ``__call__``)
        return type(case).__name__
