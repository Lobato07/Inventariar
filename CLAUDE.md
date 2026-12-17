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
- **fpdf2** para gerar o PDF (única dependência de runtime).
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
  orcamentos/        # PDFs gerados
```

O instalador **não** contém `itens.txt` nem `config.txt` (o app cria na 1ª execução), então reinstalar, atualizar ou desinstalar nunca apaga os dados do usuário.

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

## Estrutura do código (planejada)

```
inventariar/
  main.py        # GUI Tkinter
  orcamento.py   # leitura do itens.txt + cálculos (sem GUI, testável)
  pdf.py         # geração do PDF
  atualizacao.py # verifica/baixa atualização (GitHub Releases)
  versao.py      # VERSAO, fonte única da versão
tests/
  test_orcamento.py
  test_pdf.py
  test_atualizacao.py
installer/
  inventariar.iss  # script Inno Setup
```

## Comandos

```
pip install fpdf2 pyinstaller pytest
python -m pytest
python inventariar/main.py
pyinstaller --noconsole --clean --noconfirm --name Inventariar inventariar/main.py   # gera dist/Inventariar/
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

## Convenções

- Textos da interface e do PDF em português (pt-BR).
- Manter simples: sem banco de dados, sem login. Rede: a única conexão do app é para verificar/baixar atualizações; sem internet o app funciona normalmente.
- Lógica de cálculo fica fora da GUI e tem teste.
