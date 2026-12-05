"""Runner CLI — roda os testes de um diretório e sai com código de saída
refletindo o resultado.

    pygrit                     # todos os testes em "." (padrão)
    pygrit caminho/para/tests  # testes em um diretório específico

Argumentos inválidos são rejeitados com código de saída 2 em vez de produzirem
um "0 passed, 0 failed" silencioso: um caminho que não existe ou uma flag
desconhecida nunca devem parecer um CI verde.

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
        description="Descobre e executa casos de teste em um diretório.",
    )
    parser.add_argument(
        "root",
        nargs="?",
        default=".",
        help="diretório onde os arquivos test_*.py são procurados (padrão: .)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    try:
        args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    except SystemExit as exc:
        # argparse já imprimiu a mensagem; devolvemos o código em vez de
        # propagar a exceção, para que main() continue sendo chamável por código.
        code = exc.code
        return code if isinstance(code, int) else 2

    root = Path(args.root)
    if not root.is_dir():
        print(
            f"pygrit: erro: {root} não é um diretório",
            file=sys.stderr,
        )
        return 2

    cases = discover(root=root)
    lab = TestLab(cases)
    summary = lab.run()
    print(summary.text)
    for failure in summary.failures:
        print(f"  FAILED {failure.name}: {failure.error}")
    return summary.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
