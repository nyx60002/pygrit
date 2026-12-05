"""TestLab — executa casos de teste sem dependências (apenas a biblioteca
padrão)."""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Callable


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
        if not self.results:
            return
        for r in self.results:
            if "ok" not in r:
                raise ValueError("Cada item de results deve conter a chave 'ok'.")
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
        """Executa todos os casos e retorna o resumo."""
        results = []
        for case in self.cases:
            name = self._case_name(case)
            try:
                result = case()
                if inspect.isawaitable(result):
                    # Teste async: roda o loop e aguarda a corrotina.
                    asyncio.run(result)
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
