# Inventariar

App desktop (Windows) para criar orçamentos de forma simples. Público: qualquer usuário, sem conhecimento técnico.

## Objetivo

- Interface gráfica leve e intuitiva.
- Itens do usuário ficam num `.txt` na pasta de dados do app; o app lê desse arquivo.
- Montar orçamento escolhendo itens desse `.txt`.
- Desconto por item e/ou desconto geral no orçamento.
- Ao finalizar, gerar PDF com: nome do usuário, nome do cliente, data de criação, itens, descontos e total.

## Stack

- **Python 3.12** + **Tkinter** (stdlib, sem dependência de GUI externa).
- **fpdf2** para gerar o PDF (o Pillow, que vem com ele, mostra o ícone na tela).
- **truststore** para conferir o certificado do GitHub pelo Windows na atualização. São as duas únicas dependências de runtime.
- **PyInstaller** para empacotar em `.exe` (onedir).
- **Inno Setup** para o instalador: usuário escolhe a pasta de instalação, cria atalho na área de trabalho.

Motivo: leve, sem runtime extra para o cliente, instalador padrão do Windows.

## Formato do arquivo de itens (`itens.txt`)

Uma linha por item, separado por `;`, preço com vírgula ou ponto:

```
# codigo;nome;preco
P001;Parafuso 5mm;0,50
S001;Mão de obra (hora);80,00
```

- Código é obrigatório e único; busca na montagem do orçamento por código ou nome (sem diferenciar maiúsculas).
- Código duplicado: vale a primeira ocorrência, usuário é avisado.
- Linhas vazias e linhas iniciadas com `#` são ignoradas.
- Linha inválida não derruba o app: é ignorada e o usuário é avisado de qual linha.
- Se o arquivo não existir, o app cria um com exemplo.

## Pastas (após instalação)

```
<pasta escolhida>/Inventariar/
  Inventariar.exe
  itens.txt          # itens do usuário (editável)
  config.txt         # nome do usuário/empresa que vai no PDF
  clientes/          # cadastro de clientes (um JSON por cliente)
  orcamentos/        # PDFs gerados
    salvos/          # orçamentos salvos (JSON)
```

O instalador **não** contém `itens.txt`, `config.txt` nem `clientes/` (o app cria quando precisa), então reinstalar, atualizar ou desinstalar nunca apaga os dados do usuário.

## Regras de cálculo

- Valores monetários com `decimal.Decimal`, nunca `float`. Arredondar para 2 casas (ROUND_HALF_UP) só na exibição/total.
- Desconto por item: percentual (%) sobre o subtotal do item (preço × quantidade).
- Desconto geral: percentual (%) sobre a soma dos itens já com desconto.
- Desconto entre 0 e 100; quantidade > 0.
- Exibição em BRL: `R$ 1.234,56`.

## PDF

- Nome do arquivo: `orcamento_<cliente>_<AAAA-MM-DD_HHMM>.pdf` em `orcamentos/`.
- Cabeçalho: nome do usuário, nome do cliente, data (dd/mm/aaaa).
- Tabela: código, item, qtd, preço unit., desconto %, subtotal. Rodapé: subtotal, desconto geral, total.

## Estrutura do código

```
inventariar/
  main.py        # GUI Tkinter
  orcamento.py   # leitura e edição do itens.txt + cálculos (sem GUI, testável)
  salvos.py      # orçamentos salvos em JSON (sem GUI)
  clientes.py    # cadastro de clientes em JSON (sem GUI)
  pdf.py         # geração do PDF
  atualizacao.py # verifica/baixa atualização (GitHub Releases)
  versao.py      # VERSAO, fonte única da versão
  icone.ico      # gerado de docs/imagens/icone.svg
docs/
  index.html     # página de divulgação (GitHub Pages)
  imagens/       # ícone original e telas usadas na página e no README
tests/
  test_main.py
  test_orcamento.py
  test_salvos.py
  test_clientes.py
  test_pdf.py
  test_atualizacao.py
installer/
  inventariar.iss  # script Inno Setup
```

## Comandos

```
pip install fpdf2 truststore pyinstaller pytest
python -m pytest
python inventariar/main.py
pyinstaller --noconsole --clean --noconfirm --name Inventariar --icon inventariar/icone.ico --add-data "inventariar/icone.ico;." inventariar/main.py   # gera dist/Inventariar/
"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" installer\inventariar.iss   # gera installer\Output\Inventariar-Setup.exe
```

## Decisões aprovadas

Fluxo de trabalho: cada criação/alteração é proposta e aprovada pelo usuário antes de ser feita; o que for aprovado é registrado aqui.

Etapas: 1) `orcamento.py` + testes ✅ · 2) `pdf.py` ✅ · 3) GUI `main.py` ✅ · 4) PyInstaller ✅ · 5) instalador Inno Setup ✅.

- Quantidade aceita casas decimais (ex.: 1,5 hora), como `Decimal`, > 0.
- Arredondamento: subtotal de cada item é arredondado (2 casas, ROUND_HALF_UP); subtotal geral = soma desses subtotais arredondados; desconto geral arredondado; total = subtotal − desconto. Assim a conta fecha no PDF.
- Preço negativo no `itens.txt` = linha inválida (ignorada com aviso).
- `itens.txt` é lido em UTF-8 (com ou sem BOM); se falhar, em ANSI (cp1252).
- PDF usa a fonte Arial do Windows (`%WINDIR%\Fonts\arial.ttf`/`arialbd.ttf`), para aceitar qualquer caractere colado (travessão, aspas curvas).
- Nome do PDF: caracteres proibidos no Windows (`\ / : * ? " < > |`) são removidos do nome do cliente (se sobrar vazio, usa `cliente`); se o arquivo já existir, salva com `_2`, `_3`… (nunca sobrescreve).
- `pdf.py` recebe o nome do usuário pronto; leitura do `config.txt` fica na GUI (etapa 3).
- `config.txt`: nome = primeira linha não vazia que não começa com `#`; se não existir, é criado com `Minha Empresa`. O campo "Seu nome / empresa" da tela é salvo nele ao gerar o PDF.
- Pasta de dados: ao lado do `.exe` quando empacotado; ao lado do `main.py` em desenvolvimento (esses arquivos estão no `.gitignore`).
- Tela única: topo (nome/empresa, cliente) · esquerda "Itens cadastrados" (busca que filtra ao digitar, duplo clique adiciona, botões Editar itens → Bloco de Notas e Recarregar) · direita "Orçamento" (tabela + Qtd, Desc. %, Adicionar, Salvar alteração, Remover item) · rodapé (Desconto geral %, subtotal/desconto/total ao vivo, Gerar PDF → abre o PDF).
- Editar item do orçamento: selecionar a linha carrega Qtd/Desc. % nos campos; "Salvar alteração" aplica na linha selecionada.
- Erros e avisos em caixas de mensagem (`messagebox`); orçamento não é limpo após gerar o PDF.
- Empacotamento: PyInstaller onedir, sem ícone personalizado (por enquanto); saída em `dist/Inventariar/` (~46 MB, por causa do Pillow/fonttools usados pelo fpdf2).
- Instalador: sem administrador (`PrivilegesRequired=lowest`), pasta sugerida `Documentos\Inventariar` (usuário pode trocar), em pt-BR, atalho na área de trabalho (marcado por padrão) e no menu Iniciar, opção de abrir ao final. Versão 1.0.0.
- Instalador exclui `itens.txt`, `config.txt` e `orcamentos/` vindos de `dist\` (`Excludes`), caso o `.exe` tenha sido testado lá.
- Se o app não conseguir gravar o `config.txt` ao abrir, mostra mensagem explicando (em vez de fechar sem aviso).
- Atualização automática: ao abrir, o app consulta a última Release do repositório público `Lobato07/Inventariar` no GitHub; se houver versão nova, **pergunta antes** e, se o usuário aceitar, baixa o `Inventariar-Setup.exe` e instala.
  - Verificação em thread (não atrasa a abertura); sem internet/erro = segue sem avisar. Só aceita instalador vindo de `github.com/Lobato07/Inventariar/releases/download/`.
  - Instala com `/SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS` na mesma pasta (mesmo `AppId`), fecha o app, e o instalador reabre o app (`[Run]` sem `skipifsilent`).
  - Versão: fonte única em `inventariar/versao.py` (`VERSAO = "x.y.z"`, uma linha); o `.iss` lê esse arquivo; aparece no título da janela.
- Publicação de versões via GitHub Actions (`.github/workflows/release.yml`): ao enviar uma tag `vX.Y.Z`, roda os testes, confere tag = `versao.py`, gera `.exe` + instalador e cria a Release com o `Inventariar-Setup.exe`. Para lançar: mudar `versao.py`, commit, `git tag vX.Y.Z`, `git push origin main vX.Y.Z`.
- Formatação de números (qtd/desconto sem zeros sobrando, `1,5`) fica em `orcamento.formatar_numero`, usada pela GUI e pelo PDF.

## Versão 1.1.0 (22/12/2026)

Desenho e plano: `docs/superpowers/specs/2026-12-22-salvos-itens-visual-design.md` e `docs/superpowers/plans/2026-12-22-salvos-itens-visual.md`. Onde divergir das decisões acima, vale o que está aqui.

- **Três abas**: Orçamento (catálogo à esquerda, orçamento à direita), Orçamentos salvos, Itens.
- **Orçamentos salvos**: um JSON por orçamento em `orcamentos/salvos/` (`salvos.py`). Guarda nome e preço do dia; mudar o cadastro não altera orçamento salvo. Gerar PDF também salva. Arquivo ilegível fica fora da lista, com aviso, e nunca é apagado.
- **Duplicar** abre uma cópia não salva com o cliente em branco.
- **"Salvar antes?"** (Sim/Não/Cancelar) ao fechar, criar novo, abrir, duplicar e atualizar o app.
- **Cadastro de itens no app**: altera só a linha do item no `itens.txt`, preservando comentários e linhas inválidas. "Abrir itens.txt" e "Recarregar" continuam na aba Itens.
- Preço no cadastro: `1.500` é recusado com explicação (seria lido como 1,50).
- **Qtd e Desc. % valem enquanto se digita** (não há botão "Salvar alteração"). Valor inválido bloqueia salvar e gerar PDF.
- Adicionar entra com qtd 1 e o cursor em Qtd; Enter volta para a busca; Enter na busca adiciona o primeiro resultado.
- Erros de preenchimento aparecem junto ao campo; `messagebox` só para confirmações, avisos do `itens.txt` e falhas de arquivo.
- **Visual**: `ttk` com tema `clam`, paleta verde-petróleo (`#0d6664`) por enquanto; cores no topo do `main.py`, estilos em `aplicar_estilo`. Medidas em pixels passam por `px()`, que respeita a escala do Windows.
- Gravações usam arquivo temporário + troca (`orcamento.gravar_arquivo`).
- `tests/test_main.py` usa um único `Tk()` para todos os testes: criar vários falha às vezes no Windows.
- Descartado: PDF com logo/CNPJ/validade/observações (pessoal demais, varia conforme o cliente).
- Ideias para depois: envio por WhatsApp.

## Versão 1.2.0 (22/12/2026)

Desenho e plano: `docs/superpowers/specs/2026-12-22-orcamento-flexivel-design.md` e `docs/superpowers/plans/2026-12-22-orcamento-flexivel.md`. Onde divergir das decisões acima, vale o que está aqui.

- **Preço por orçamento**: campo Preço junto de Qtd e Desc. %, vale só naquele orçamento e nunca altera o `itens.txt`. Mesmas regras do cadastro (`orcamento.ler_preco`).
- **Item avulso**: nome e preço, sem cadastro; é um `Item` com código vazio (coluna Código em branco no PDF). O formato do JSON salvo não mudou.
- **Item repetido**: adicionar de novo seleciona a linha que existe, com aviso; não soma a quantidade. Avulsos podem repetir.
- **Duplicar**: se algum preço for diferente do cadastro, mostra a lista e pergunta se usa os preços do cadastro (vale para todos os listados). Abrir nunca muda preços.
- **Abrir pasta dos PDFs** na aba Orçamentos salvos.
- **PDF**: coluna "Desc. %" só se algum item tiver desconto; "Subtotal" e "Desconto geral" só se houver desconto geral.

## Versão 1.3.0 (22/12/2026)

Desenho: `docs/superpowers/specs/2026-12-22-cara-nova-e-pagina-design.md`. Onde divergir das decisões acima, vale o que está aqui.

- **Identidade "Talão"**: azul caneta `#1b3a9c`, amarelo via `#ffd23f`, seleção `#fff1b8`; nome Inventariar mantido.
- **Ícone** na janela, no `.exe`, no instalador e nos atalhos, e com o nome à esquerda das abas. Original em `docs/imagens/icone.svg`; ao mudar, gerar de novo o `inventariar/icone.ico` (16 a 256 px).
- **Faixa amarela** de ponta a ponta no rodapé do orçamento, com o total em azul.
- "Adicionar" e "Item avulso..." lado a lado.
- **Página de divulgação** em `docs/index.html`, no ar em https://lobato07.github.io/Inventariar/ (GitHub Pages, `main` + `/docs`; todo push na `main` a atualiza): um arquivo só, sem dependências, com um talão de demonstração. O cálculo dela segue as regras do app; mudar um exige mudar o outro.
- README e página dizem "em fase de testes, gratuito neste período"; não prometer gratuidade permanente.

## Versão 1.4.0 (29/12/2026)

Desenho e plano: `docs/superpowers/specs/2026-12-29-clientes-design.md` e `docs/superpowers/plans/2026-12-29-clientes.md`. Sugestão de um usuário do app (decoração de festas). Onde divergir das decisões acima, vale o que está aqui.

- **Aba Clientes** (entre Orçamentos salvos e Itens): nome, telefone, nascimento, CPF, RG, CEP, endereço e subclientes. Só o nome é obrigatório, e ele não repete (sem diferenciar maiúsculas e acentos).
- **Subcliente** é só um nome dentro do cliente (ex.: orçamento da Alice Prado, decoração para a Clara); na ficha, separados por vírgula. Não tem data de nascimento.
- **No orçamento**, Cliente e Subcliente são campos de escolher ou digitar; nome sem cadastro continua valendo. Trocar de cliente limpa o subcliente que não for do novo.
- **Aniversário**: conta só o do cliente (o do subcliente daria desconto em quase toda festa). No mês, aparece um aviso abaixo do campo Cliente; quem vende digita o desconto no "Desconto geral %". Nada é aplicado sozinho.
- **Orçamentos salvos**: filtros Cliente e Subcliente no lugar da busca. Nome completo mostra só aquele cliente; parte do nome mostra todos os que a contêm.
- **Ligação**: o JSON do orçamento ganhou `id_cliente` e `subcliente`, opcionais (`FORMATO` continua 1). Renomear o cliente muda o nome nos orçamentos ligados; os sem ligação (antigos) entram pelo nome igual. Excluir cliente não apaga orçamentos.
- **PDF**: "Referente a: <subcliente>" só se houver. CPF, RG, endereço e demais dados do cliente não vão para o PDF.
- Limites: CPF e RG ficam em arquivo sem senha no computador; renomear um subcliente não muda orçamentos já salvos.

## Versão 1.4.1 (29/12/2026)

Um usuário não recebeu o aviso da 1.4.0. Onde divergir das decisões acima, vale o que está aqui.

- **Causa provável** (não confirmada no computador dele): o Python só aceita os certificados raiz já instalados no Windows; sem o "ISRG Root X1", usado pelo GitHub, a verificação falhava em silêncio. Reproduzido com sites de raízes não instaladas.
- **Conexão** (`atualizacao.conectar`): certificado conferido pelo Windows (`truststore`), que busca a raiz que faltar. Nunca desligar a conferência. Espera de até 15 s.
- **Botão "Verificar atualização"** no alto da janela: diz se já é a versão mais recente ou mostra o motivo da falha e oferece a página de download. Ao abrir, a verificação continua sem avisar falhas.
- `atualizacao.verificar` levanta o erro; quem decide se mostra é a tela (`ao_verificar`).
- Quem tem o problema numa versão até a 1.4.0 precisa instalar uma vez à mão.

## Convenções

- Textos da interface e do PDF em português (pt-BR).
- Manter simples: sem banco de dados, sem login. Rede: a única conexão do app é para verificar/baixar atualizações; sem internet o app funciona normalmente.
- Lógica de cálculo fica fora da GUI e tem teste.
