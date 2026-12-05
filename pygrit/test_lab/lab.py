"""TestLab — executa casos de teste sem dependências (apenas a biblioteca
padrão)."""

from __future__ import annotations

import asyncio
import inspect
import os
import threading
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Callable


class TestTimeoutError(Exception):
    """Um caso não terminou dentro do tempo limite configurado (issue #9).

    Sem timeout, um caso travado (``await`` que nunca completa, deadlock em
    thread) trava o run inteiro sem indicar qual teste é o culpado.
    """

    def __init__(self, name: str, timeout: float) -> None:
        self.name = name
        self.timeout = timeout
        super().__init__(f"{name} excedeu o timeout de {timeout:g}s")


def timeout_from_env(default: float | None = None) -> float | None:
    """Lê ``PYGRIT_TIMEOUT`` (segundos por caso). Ausente/inválido => ``default``."""
    raw = os.environ.get("PYGRIT_TIMEOUT")
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    return value if value > 0 else default


def _run_timed(case: Callable[..., Any], name: str, timeout: float | None) -> Any:
    """Chama ``case`` respeitando ``timeout``.

    Sem timeout, chama direto — comportamento histórico, sem thread extra. Com
    timeout, roda em uma thread daemon e desiste após ``timeout`` segundos. A
    thread não pode ser morta à força: ela segue em background, então o caso
    expirado é considerado perdido e o run continua no próximo.
    """
    if timeout is None:
        return case()

    outcome: list[Any] = []
    error: list[BaseException] = []

    def worker() -> None:
        try:
            outcome.append(case())
        except BaseException as exc:  # noqa: BLE001 - repassado ao chamador
            error.append(exc)

    thread = threading.Thread(target=worker, name=f"pygrit-case-{name}", daemon=True)
    thread.start()
    thread.join(timeout)
    if thread.is_alive():
        raise TestTimeoutError(name, timeout)
    if error:
        raise error[0]
    return outcome[0] if outcome else None


def _await_case(coro: Any, name: str, timeout: float | None) -> None:
    """Aguarda ``coro``; com timeout, converte o estouro em ``TestTimeoutError``."""

    async def _with_limit() -> Any:
        if timeout is None:
            return await coro
        try:
            return await asyncio.wait_for(coro, timeout)
        except asyncio.TimeoutError:
            raise TestTimeoutError(name, timeout) from None

    asyncio.run(_with_limit())


@dataclass
class Failure:
    """Representa um caso de teste que falhou."""

    name: str
    error: BaseException


@dataclass
class Summary:
    """Resumo do resultado da execução."""

    results: list[dict]
    passed: int = 0
    failed: int = 0
    failures: list[Failure] = field(default_factory=list)

    def __post_init__(self) -> None:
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

    def __init__(
        self,
        cases: Iterable[Callable[..., Any]] | None = None,
        timeout: float | None = None,
    ) -> None:
        """``timeout`` (segundos por caso) vem de ``PYGRIT_TIMEOUT`` quando omitido.

        ``None`` mantém o comportamento histórico: nenhum limite. Um caso que
        estoura o limite vira falha com :class:`TestTimeoutError` e o run segue.
        """
        self.timeout: float | None = timeout_from_env(timeout)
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

        Com ``timeout`` definido, um caso que estoura o limite vira
        :class:`TestTimeoutError` e o run continua no caso seguinte.
        """
        results = []
        for case in self.cases:
            name = self._case_name(case)
            try:
                result = _run_timed(case, name, self.timeout)
                if inspect.isawaitable(result):
                    # Teste async: roda o loop e aguarda a corrotina.
                    _await_case(result, name, self.timeout)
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
