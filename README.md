# pygrit

**Test-lab harness** — descobre e executa automaticamente casos de teste a
partir de módulos `test_*.py`. Zero dependências no tempo de execução; até
mesmo os próprios testes do pygrit rodam com o `pytest` (dev-only).

Boas para qualquer projeto Python pequeno:

```text
pygrit                    # roda todos os testes em "."
pygrit caminho/testes     # roda os testes em um diretório
```

## Instalação (desenvolvimento)

```bash
pip install -e ".[dev]"      # ou: python -m venv .venv && source .venv/bin/activate
python -m pytest -q          # executa os próprios testes do pygrit
pygrit                       # roda o test-lab do projeto atual
```

## Como funciona

1. `pygrit.all_tests.discover(root)` percorre um diretório e coleta callables
   de módulos `test_*.py` (funções e métodos de classe começando com
   `test_`). Zero dependências — usa apenas a biblioteca padrão.
2. `pygrit.test_lab.TestLab` recebe esses casos e os executa, retornando um
   `Summary` (`.passed`, `.failed`, `.failures`, `.exit_code`).
3. `pygrit.scripts.runner` é o CLI: imprime o resumo e sai com
   `0` (tudo passou) ou `1` ( algum falhou).

```python
from pygrit.all_tests import discover
from pygrit.test_lab.lab import TestLab

lab = TestLab(discover("tests"))
summary = lab.run()
assert summary.exit_code == 0
```

## Estrutura

```text
pygrit/
  pyproject.toml
  pygrit/
    __init__.py
    all_tests.py     # descoberta automática
    test_lab/
      lab.py         # TestLab + Summary
    scripts/
      runner.py      # CLI
  tests/
    test_testlab.py
    test_all_tests.py
```

## Boas para contribuir

*Toda PR deve descrever um teste / problema / melhoria específico.*

- `good first issue` — tarefa pronta para quem está começando.
- `bug` — reprodutível; inclui passo a passo e traço.
- `enhancement` — melhorar uma função existente.
- `feature` — nova funcionalidade bem delimitada.
- `security` — possível vulnerabilidade; acesse primeiro com conta privada.

Veja aqui duas `good first issue` abertas para começar:

1. [#2 — Adicione um teste de fronteira ao runner](https://github.com/nyx60002/pygrit/issues/2)
   — novo teste em `tests/` cobrindo um `test_*.py` com várias funções
   (incluindo uma que falha) e validando os passos/falhas e o `exit_code`
   reportados por `pygrit.scripts.runner`. Nenhuma mudança de API.
2. [#9 — Timeouts para testes](https://github.com/nyx60002/pygrit/issues/9)
   — limite de tempo por caso, para que um teste travado não pendure o
   harness inteiro.

O console script instalado é `pygrit = pygrit.scripts.runner:main`
(ver `pyproject.toml`), então `pygrit` e `python -m pygrit.scripts.runner`
executam o mesmo CLI.
