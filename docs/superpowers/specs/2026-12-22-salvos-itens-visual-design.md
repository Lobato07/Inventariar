# Inventariar 1.1.0: orçamentos salvos, cadastro de itens e novo visual

Situação: aprovado em 22/12/2026. Esboço: `2026-12-22-esboco-visual.html` (vale a **opção A**).

## Por quê

O público é qualquer pessoa, sem conhecimento técnico. Hoje o orçamento se perde ao fechar o app e o
cadastro de itens exige editar um arquivo no Bloco de Notas. O visual deve deixar claro o próximo passo.

**Fora do escopo:** mudanças no conteúdo do PDF, clientes salvos, WhatsApp, banco de dados, tema escuro.
**Seria um fracasso se:** perdesse dados do usuário, ficasse mais difícil para quem já usa, ou exigisse
nova dependência.

## Abordagens de layout

- **A: catálogo sempre à vista (escolhida pelo usuário).** Mostra o que existe e lembra a tela atual;
  a tabela do orçamento fica mais estreita.
- **B: menu lateral e busca.** Mais rápida com muitos itens, mas exige lembrar nomes.

Técnica: `ttk` com o tema `clam` personalizado. CustomTkinter foi descartado por ser dependência nova só por aparência.

## Telas (abas no topo)

### Orçamento
- Topo: nome/empresa, cliente e botão **Novo orçamento**.
- Esquerda: busca e catálogo (nome com o código embaixo, preço à direita).
- Adicionar (botão, duplo clique ou Enter): entra com qtd 1 e desconto 0, já selecionado e com o cursor em Qtd.
  Repetir o item cria outra linha, como hoje.
- Direita: tabela do orçamento e, embaixo, Qtd e Desc. % da linha selecionada, mais **Remover**.
- Qtd e Desc. % valem **enquanto se digita**, sem botão "Aplicar": evita gerar o PDF com um valor digitado e não aplicado.
- Rodapé: desconto geral, subtotal, desconto, total em destaque, **Salvar** e **Gerar PDF** (botão principal).

### Orçamentos salvos
- Cliente, data da alteração, nº de itens e total; mais recentes primeiro; busca por cliente.
- **Abrir** (ou duplo clique), **Duplicar**, **Excluir** (com confirmação; os PDFs não são apagados).
- Lista vazia mostra uma frase explicando como salvar o primeiro.

### Itens
- Código, nome e preço; busca; **Novo item**, **Editar** (ou duplo clique), **Excluir** (com confirmação).
- Novo/Editar abrem uma janela pequena com os três campos.
- **Abrir itens.txt** e **Recarregar** continuam, como botões secundários, para edição em massa.

## Regras: orçamentos salvos

- Um arquivo JSON por orçamento em `orcamentos/salvos/`, nomeado por data e hora, sem sobrescrever outro.
  O instalador e o `.gitignore` já excluem `orcamentos/`.
- Conteúdo: versão do formato, cliente, data da alteração, desconto geral e linhas (código, nome, preço, qtd, desconto).
  Números gravados como texto e lidos como `Decimal`.
- Salvar exige cliente, ao menos um item e valores válidos. Salvar de novo atualiza o mesmo arquivo.
- Gravação em arquivo temporário e troca no final, para uma queda não corromper o que existia.
- Gerar PDF também salva. Se só o salvamento falhar, o PDF é gerado e o usuário é avisado.
- Reabrir mantém nome e preço do dia em que foi salvo. O nome/empresa é sempre o atual da tela.
- Duplicar abre uma cópia não salva, com os mesmos itens, preços e descontos e com o cliente vazio.
- Alterações não salvas: fechar, Novo, Abrir, Duplicar e atualizar o app perguntam "Salvar antes?" (Sim/Não/Cancelar).
  Se salvar falhar, a ação é cancelada. Orçamento sem itens não gera pergunta.
- Excluir o orçamento que está aberto o mantém na tela, como não salvo.
- Arquivo ilegível não derruba o app nem é apagado: fica fora da lista e o usuário é avisado.

## Regras: itens

- Antes de gravar, o `itens.txt` é relido, para não perder edição feita no Bloco de Notas.
- Só a linha do item muda. Comentários, linhas vazias e linhas inválidas são preservados. Grava em UTF-8,
  também com arquivo temporário e troca no final.
- Código e nome obrigatórios, sem `;` nem quebra de linha; código não começa com `#` e é único; preço >= 0.
- Código repetido no arquivo: editar muda a primeira ocorrência; excluir remove todas, senão a repetida reapareceria.
- Editar ou excluir um item não altera orçamentos salvos nem o que está na tela.

## Visual

- Destaque `#0d6664`, fundo `#f5f7f6`, painéis `#ffffff`, bordas `#d3dad9`, texto `#1d2b2a`,
  texto secundário `#4b5c5a`, seleção `#dcecea`. Fonte Segoe UI.
- Erros de preenchimento em vermelho junto ao campo. Caixas de mensagem só para confirmações, avisos do
  `itens.txt` e falhas de arquivo.
- Tudo utilizável por teclado, com foco visível. Alturas de linha e larguras respeitam a escala do Windows (125%, 150%).
- Tamanho mínimo da janela: 900×560.

## Código e testes

- `inventariar/salvos.py` (novo, sem GUI): salvar, listar, abrir, excluir.
- `inventariar/orcamento.py`: incluir, editar e excluir item no `itens.txt`.
- `inventariar/main.py`: três abas e estilo. `pdf.py` não muda. `atualizacao.py` não muda.
- Testes: salvar e reabrir sem perder precisão, arquivo corrompido, colisão de nome, preservação de comentários,
  código repetido, validações e arquivo ANSI. A tela é conferida abrindo o app.
- `versao.py` passa a `1.1.0`. Publicar a versão só quando o usuário pedir.
