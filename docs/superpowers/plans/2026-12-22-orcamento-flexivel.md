# Inventariar 1.2.0: plano de implementação

**Objetivo:** preço por orçamento, item avulso, aviso de item repetido, preços atuais ao duplicar, abrir a pasta dos PDFs e PDF sem desconto zerado.
**Arquitetura:** o preço alterado e o avulso ficam no `Item` da própria linha (avulso = código vazio); o JSON salvo não muda. Regras em `orcamento.py`, conteúdo do PDF em funções puras, `main.py` só liga as telas.
**Desenho:** `docs/superpowers/specs/2026-12-22-orcamento-flexivel-design.md`
**Restrições:** Python 3.12, sem nova dependência, `Decimal` nunca `float`, textos em pt-BR, `FORMATO` do JSON continua 1. Sem commits até o usuário pedir.

## Pontos de atenção (cada um com teste)

- Preço inválido na linha (vazio, `-1`, `1.500`) bloqueia salvar e PDF, com o cursor em Preço.
- Trocar de linha não leva o preço de uma para a outra.
- Dois avulsos iguais não são tratados como item repetido.
- Abrir um orçamento salvo nunca pergunta sobre preços nem os muda.
- Avulso salvo reabre igual e sai no PDF.

## Tarefa 1: regras (`orcamento.py`, `tests/test_orcamento.py`)

- [x] Testes, ver falhar, implementar, ver passar:
  - `ler_preco(texto: str) -> Decimal` (`ErroCampo` com `.campo == "preco"`), tirada de `validar_item`, que passa a usá-la
  - `validar_avulso(nome: str, preco: str) -> Item` (código `""`)
  - `texto_preco(valor: Decimal) -> str` (`Decimal("0.50")` -> `"0,50"`), usada na gravação e nos campos

## Tarefa 2: PDF (`pdf.py`, `tests/test_pdf.py`)

- [x] Testes, ver falhar, implementar, ver passar:
  - `montar_tabela(linhas) -> list` (primeira linha = colunas `(título, largura, alinhamento)`; sem "Desc. %" se nenhum item tiver desconto)
  - `montar_resumo(linhas, desconto_geral) -> list[tuple[str, str]]` (só `Total` se o desconto geral for 0)

## Tarefa 3: telas (`main.py`, `tests/test_main.py`)

- [x] Testes, ver falhar, implementar, ver passar:
  - campo Preço na linha; nome/erro numa linha própria; Tab na ordem Preço, Qtd, Desc.
  - `JanelaItem(app, titulo, botao, campos, confirmar, depois)`, usada pelo cadastro e pelo avulso
  - `App.novo_avulso()`, `App.incluir(item)`, item repetido em `App.adicionar()`
  - `App.precos_do_cadastro(linhas) -> list`, usada só ao duplicar
  - `App.abrir_pasta()`
- [x] Abrir o app e conferir as telas no tamanho normal e no mínimo.

## Tarefa 4: fechamento

- [x] `versao.py` = 1.2.0, `CLAUDE.md`, `COMO_LANCAR_ATUALIZACAO.txt`.
- [x] Todos os testes; conferir um PDF com e outro sem descontos; revisar o diff.
