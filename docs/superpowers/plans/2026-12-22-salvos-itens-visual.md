# Inventariar 1.1.0: plano de implementação

**Objetivo:** salvar e reabrir orçamentos, cadastrar itens no app e renovar o visual.
**Arquitetura:** dados sem GUI em `orcamento.py` e `salvos.py`; `main.py` só monta as telas (ttk/clam) e chama essas funções.
**Desenho:** `docs/superpowers/specs/2026-12-22-salvos-itens-visual-design.md`
**Restrições:** Python 3.12, sem nova dependência, `Decimal` nunca `float`, textos em pt-BR, `pdf.py` e `atualizacao.py` não mudam. Sem commits até o usuário pedir.

## Pontos de atenção (cada um com teste)

- "1.500" digitado como preço não pode virar R$ 1,50 sem aviso.
- Número enorme em Qtd mostra erro, não quebra a tela.
- Valor inválido em Qtd bloqueia salvar e gerar PDF.
- Código repetido no `itens.txt` não reaparece depois de excluir.
- JSON corrompido fica fora da lista e continua no disco.

## Tarefa 1: itens (`orcamento.py`, `tests/test_orcamento.py`)

- [x] Testes, ver falhar, implementar, ver passar:
  - `class ErroCampo(ValueError)`, com `.campo` em `codigo | nome | preco`
  - `validar_item(codigo: str, nome: str, preco: str) -> Item`
  - `gravar_item(caminho, item: Item, codigo_antigo: str | None = None) -> None`
  - `excluir_item(caminho, codigo: str) -> None`
  - `gravar_arquivo(caminho, texto: str) -> None` (temporário + `os.replace`)

## Tarefa 2: orçamentos salvos (`salvos.py`, `tests/test_salvos.py`)

- [x] Testes, ver falhar, implementar, ver passar:
  - `Orcamento(caminho, cliente, alterado_em, desconto_geral, linhas)`, linhas = `[Item, qtd, desconto]`
  - `salvar(pasta, cliente, linhas, desconto_geral, caminho=None, agora=None) -> Path`
  - `abrir(caminho) -> Orcamento` (`ValueError` se ilegível)
  - `listar(pasta) -> tuple[list[Orcamento], list[str]]` (recentes primeiro; nomes ilegíveis)

## Tarefa 3: telas (`main.py`, `tests/test_main.py`)

- [x] Três abas, estilo, edição ao digitar, erros junto ao campo, "Salvar antes?", janela de item.
- [x] Teste do fluxo: adicionar, editar, salvar, reabrir, duplicar, excluir, cancelar ao fechar.
- [x] Abrir o app e conferir as telas no tamanho normal e no mínimo.

## Tarefa 4: fechamento

- [x] `versao.py` = `1.1.0`; CLAUDE.md atualizado; testes completos; gerar o `.exe` e abrir.
