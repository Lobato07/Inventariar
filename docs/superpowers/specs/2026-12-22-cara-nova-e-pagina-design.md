# Versão 1.3.0: cara nova e página de divulgação

**Situação:** proposta "Talão" aprovada em 22/12/2026, com o nome Inventariar mantido.

**Objetivo:** dar identidade própria ao app (cores e ícone) e ter uma página para divulgá-lo durante o período de testes.

**Fora do escopo:** mudar regras, abas ou conteúdo do PDF; cobrança; domínio próprio.

## Identidade

- Ícone: bloco de orçamento branco com faixa amarela embaixo (o total), em fundo azul.
- Cores: azul caneta `#1b3a9c`, amarelo via `#ffd23f`, seleção `#fff1b8`, fundo `#f3f5fb`, texto `#16203a`.
- `docs/imagens/icone.svg` é o original; `inventariar/icone.ico` é gerado dele (16 a 256 px).

## App

- Ícone na janela, no `.exe`, no instalador e nos atalhos. Ícone e nome à esquerda das abas.
- Rodapé do orçamento vira uma faixa amarela de ponta a ponta, com o total em azul.
- "Adicionar" e "Item avulso..." lado a lado. O resto fica no lugar.

## Página (`docs/index.html`)

- Um arquivo HTML, sem dependências, para o GitHub Pages (pasta `/docs` da `main`).
- No topo, um talão de demonstração que recalcula o total com as mesmas regras do app.
- Depois: tela do app, vantagens, passos, download e instalação, perguntas, contato.
- Diz que está em testes e que o uso é gratuito neste período. Sem depoimentos nem números inventados.

## Abordagens do ícone na tela

1. **Pillow (escolhida):** já vem com o fpdf2 e reduz o `.ico` com qualidade em qualquer escala do Windows.
2. Um PNG por escala: mais arquivos para manter.
3. Desenhar no Tkinter: bordas serrilhadas.
