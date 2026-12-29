"""Geração do PDF do orçamento."""
import os
import re
from datetime import datetime
from pathlib import Path

from fpdf import FPDF

from orcamento import formatar_brl, formatar_numero, subtotal_linha, totais

FONTES = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
COLUNAS = (("Código", 15, "LEFT"), ("Item", 45, "LEFT"), ("Qtd", 10, "RIGHT"),
           ("Preço unit.", 18, "RIGHT"), ("Desc. %", 12, "RIGHT"), ("Subtotal", 20, "RIGHT"))


def nome_arquivo(pasta, cliente, agora):
    """orcamento_<cliente>_<AAAA-MM-DD_HHMM>.pdf, sem sobrescrever (_2, _3...)."""
    limpo = re.sub(r'[\\/:*?"<>|]', "", cliente).strip(" .") or "cliente"
    base = f"orcamento_{limpo}_{agora:%Y-%m-%d_%H%M}"
    caminho, n = Path(pasta) / f"{base}.pdf", 2
    while caminho.exists():
        caminho, n = Path(pasta) / f"{base}_{n}.pdf", n + 1
    return caminho


def montar_tabela(linhas):
    """[colunas, linha, linha...]. "Desc. %" só entra se algum item tiver desconto."""
    tabela = [COLUNAS] + [(item.codigo, item.nome, formatar_numero(qtd), formatar_brl(item.preco),
                           f"{formatar_numero(desc)}%", formatar_brl(subtotal_linha(item.preco, qtd, desc)))
                          for item, qtd, desc in linhas]
    if not any(desc for _, _, desc in linhas):
        tabela = [l[:4] + l[5:] for l in tabela]
    return tabela


def montar_resumo(linhas, desconto_geral):
    """(rótulo, valor) do rodapé. Sem desconto geral, só o total."""
    subtotal, desconto, total = totais([(i.preco, q, d) for i, q, d in linhas], desconto_geral)
    resumo = [("Subtotal", formatar_brl(subtotal)),
              (f"Desconto geral ({formatar_numero(desconto_geral)}%)", "- " + formatar_brl(desconto)),
              ("Total", formatar_brl(total))]
    return resumo if desconto_geral else resumo[-1:]


def gerar_pdf(pasta, usuario, cliente, linhas, desconto_geral, agora=None, subcliente=""):
    """linhas: (Item, qtd, desconto %). Retorna o caminho do PDF criado."""
    agora = agora or datetime.now()
    colunas, *corpo = montar_tabela(linhas)
    titulos, larguras, lados = zip(*colunas)
    resumo = montar_resumo(linhas, desconto_geral)

    pdf = FPDF(format="A4")
    pdf.add_font("Arial", "", FONTES / "arial.ttf")
    pdf.add_font("Arial", "B", FONTES / "arialbd.ttf")
    pdf.add_page()

    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, usuario, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Arial", "", 11)
    pdf.cell(0, 7, f"Orçamento para: {cliente}", new_x="LMARGIN", new_y="NEXT")
    if subcliente:
        pdf.cell(0, 7, f"Referente a: {subcliente}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, f"Data: {agora:%d/%m/%Y}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    pdf.set_font("Arial", "", 10)
    with pdf.table(col_widths=larguras, text_align=lados) as tabela:
        for linha in (titulos, *corpo):
            tabela.row(linha)

    pdf.ln(5)
    for rotulo, valor in resumo:
        pdf.set_font("Arial", "B" if rotulo == "Total" else "", 12 if rotulo == "Total" else 11)
        pdf.cell(140, 8, rotulo, align="R")
        pdf.cell(0, 8, valor, align="R", new_x="LMARGIN", new_y="NEXT")

    Path(pasta).mkdir(parents=True, exist_ok=True)
    caminho = nome_arquivo(pasta, cliente, agora)
    pdf.output(str(caminho))
    return caminho
