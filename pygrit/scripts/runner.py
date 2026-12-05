"""Runner CLI — roda os testes de um diretório e sai com código de saída
refletindo o resultado.

    pygrit                     # todos os testes em "." (padrão)
    pygrit caminho/para/tests  # testes em um diretório específico

Sem dependências: apenas os módulos ``pygrit`` (próprios) + stdlib.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pygrit.all_tests import discover
from pygrit.test_lab.lab import Summary, TestLab


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pygrit",
        description="Descobre e executa casos de teste em módulos test_*.py.",
    )
    parser.add_argument(
        "root",
        nargs="?",
        default=".",
        help="Diretório raiz para descoberta de testes (padrão: .)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)
    try:
        parsed = _build_parser().parse_args(raw_args)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2

    root = Path(parsed.root)
    cases = discover(root=root)

    lab = TestLab(cases)
    summary = lab.run()

    print(summary.text)
    for failure in summary.failures:
        print(f"  FAILED {failure.name}: {failure.error}")

    return summary.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
