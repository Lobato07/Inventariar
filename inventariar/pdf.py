"""Geração do PDF do orçamento."""
import os
import re
from datetime import datetime
from pathlib import Path

from fpdf import FPDF

from orcamento import formatar_brl, subtotal_linha, totais

FONTES = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"


def _numero(valor):
    """Decimal('1.50') -> '1,5'; Decimal('10') -> '10'."""
    return format(valor.normalize(), "f").replace(".", ",")


def nome_arquivo(pasta, cliente, agora):
    """orcamento_<cliente>_<AAAA-MM-DD_HHMM>.pdf, sem sobrescrever (_2, _3...)."""
    limpo = re.sub(r'[\\/:*?"<>|]', "", cliente).strip(" .") or "cliente"
    base = f"orcamento_{limpo}_{agora:%Y-%m-%d_%H%M}"
    caminho, n = Path(pasta) / f"{base}.pdf", 2
    while caminho.exists():
        caminho, n = Path(pasta) / f"{base}_{n}.pdf", n + 1
    return caminho


def gerar_pdf(pasta, usuario, cliente, linhas, desconto_geral, agora=None):
    """linhas: (Item, qtd, desconto %). Retorna o caminho do PDF criado."""
    agora = agora or datetime.now()
    subtotal, desconto, total = totais([(i.preco, q, d) for i, q, d in linhas], desconto_geral)

    pdf = FPDF(format="A4")
    pdf.add_font("Arial", "", FONTES / "arial.ttf")
    pdf.add_font("Arial", "B", FONTES / "arialbd.ttf")
    pdf.add_page()

    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, usuario, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Arial", "", 11)
    pdf.cell(0, 7, f"Orçamento para: {cliente}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, f"Data: {agora:%d/%m/%Y}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    pdf.set_font("Arial", "", 10)
    with pdf.table(col_widths=(15, 45, 10, 18, 12, 20),
                   text_align=("LEFT", "LEFT", "RIGHT", "RIGHT", "RIGHT", "RIGHT")) as tabela:
        tabela.row(("Código", "Item", "Qtd", "Preço unit.", "Desc. %", "Subtotal"))
        for item, qtd, desc in linhas:
            tabela.row((item.codigo, item.nome, _numero(qtd), formatar_brl(item.preco),
                        f"{_numero(desc)}%", formatar_brl(subtotal_linha(item.preco, qtd, desc))))

    pdf.ln(5)
    resumo = [("Subtotal", formatar_brl(subtotal)),
              (f"Desconto geral ({_numero(desconto_geral)}%)", "- " + formatar_brl(desconto)),
              ("Total", formatar_brl(total))]
    for rotulo, valor in resumo:
        pdf.set_font("Arial", "B" if rotulo == "Total" else "", 12 if rotulo == "Total" else 11)
        pdf.cell(140, 8, rotulo, align="R")
        pdf.cell(0, 8, valor, align="R", new_x="LMARGIN", new_y="NEXT")

    Path(pasta).mkdir(parents=True, exist_ok=True)
    caminho = nome_arquivo(pasta, cliente, agora)
    pdf.output(str(caminho))
    return caminho
