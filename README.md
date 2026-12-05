# pygrit

**Test-lab harness** — descobre e executa automaticamente casos de teste a
partir de módulos `test_*.py`. Zero dependências no tempo de execução; até
mesmo os próprios testes do pygrit rodam com o `pytest` (dev-only).

Boas para qualquer projeto Python pequeno:

```text
pygrit                    # roda todos os testes em "."
pygrit caminho/testes     # roda os testes em um diretório
```

Códigos de saída:

| Código | Significado |
| --- | --- |
| `0` | todos os casos passaram |
| `1` | pelo menos um caso falhou |
| `2` | uso inválido: flag desconhecida, mais de um argumento, ou um `root` que não é diretório |

O código `2` existe para que um erro de digitação não pareça um CI verde: antes,
`pygrit --bogus` rodava zero testes e saía com `0`. O `root` continua sendo um
único argumento posicional opcional, então `pygrit` e `pygrit caminho/testes`
seguem funcionando como antes.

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

   O contrato de `root` é explícito:

   | `root` | Comportamento |
   | --- | --- |
   | diretório | percorre com `rglob(pattern)` e ignora arquivos `_*.py` |
   | arquivo `.py` | importa só esse arquivo e devolve os casos dele |
   | caminho inexistente | levanta `FileNotFoundError` |
   | outro tipo de arquivo | levanta `ValueError` |

   Antes, um arquivo era aceito pela assinatura e devolvia `[]` em silêncio —
   nem `on_skip` era chamado (issue #19).
2. `pygrit.test_lab.TestLab` recebe esses casos e os executa, retornando um
   `Summary` (`.passed`, `.failed`, `.failures`, `.exit_code`).
   Exceções comuns de um caso contam como falha. `KeyboardInterrupt` (Ctrl-C) e
   `SystemExit` (`sys.exit` dentro de um teste) **propagam** por `run()` — eles
   significam "pare o processo", não "este teste falhou". Antes ambos eram
   engolidos e viravam `1 failed`, o que impedia interromper uma suíte travada
   (issue #11). No CLI, um `sys.exit(2)` em um teste portanto encerra o `pygrit`
   com código `2`, preservando a intenção do autor do teste.

   `Summary` tem um contrato explícito: apenas `results` é entrada. `passed`,
   `failed` e `failures` são derivados e não podem ser passados ao construtor
   (isso levanta `TypeError`); antes a assinatura os aceitava e os zerava em
   silêncio. Um item de `results` sem a chave `ok` levanta `ValueError` com a
   posição inválida (issue #16).

   Casos `async` são aguardados mesmo quando `run()` é chamado de dentro de um
   loop já ativo (Jupyter, ASGI): a corrotina roda em uma thread separada com
   loop próprio, então o loop do chamador não é tocado (issue #15).

   Cada caso pode ter um **timeout** (segundos). Configure com
   `TestLab(cases, timeout=…)` ou com a variável de ambiente `PYGRIT_TIMEOUT`;
   sem isso não há limite, mantendo o comportamento histórico. Um caso que
   estoura o limite vira `TestTimeoutError` com o nome do teste e o limite na
   mensagem, e o run continua no caso seguinte (issue #9).

   ```python
   lab = TestLab(cases, timeout=5)
   summary = lab.run()   # caso travado vira falha, não trava o processo
   ```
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
