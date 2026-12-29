import sys
from datetime import datetime
from decimal import Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "inventariar"))
import pdf  # noqa: E402
from orcamento import Item  # noqa: E402
from pdf import gerar_pdf, montar_resumo, montar_tabela  # noqa: E402

AGORA = datetime(2026, 12, 17, 9, 5)
LINHAS = [
    (Item("P001", "Parafuso 5mm – inox “especial” " + "nome longo " * 10, D("0.50")), D("100"), D("10")),
    (Item("S001", "Mão de obra (hora)", D("80.00")), D("1.5"), D("0")),
]


def test_gera_pdf_com_nome_esperado(tmp_path):
    caminho = gerar_pdf(tmp_path / "orcamentos", "Minha Empresa", "João Silva", LINHAS, D("5"), AGORA)
    assert caminho == tmp_path / "orcamentos" / "orcamento_João Silva_2026-12-17_0905.pdf"
    assert caminho.read_bytes().startswith(b"%PDF")


def test_subcliente_so_aparece_quando_ha(tmp_path, monkeypatch):
    textos = []
    original = pdf.FPDF.cell
    monkeypatch.setattr(pdf.FPDF, "cell", lambda self, w=None, h=None, text="", *a, **k:
                        textos.append(text) or original(self, w, h, text, *a, **k))
    gerar_pdf(tmp_path, "Empresa", "Alice", LINHAS, D("0"), AGORA)
    assert not [t for t in textos if t.startswith("Referente")]
    gerar_pdf(tmp_path, "Empresa", "Alice", LINHAS, D("0"), AGORA, subcliente="Clara")
    assert "Orçamento para: Alice" in textos and "Referente a: Clara" in textos


def test_nao_sobrescreve_e_limpa_nome_do_cliente(tmp_path):
    nomes = [gerar_pdf(tmp_path, "Empresa", 'A/B: "C"?', LINHAS, D("0"), AGORA).name for _ in range(3)]
    assert nomes == ["orcamento_AB C_2026-12-17_0905.pdf",
                     "orcamento_AB C_2026-12-17_0905_2.pdf",
                     "orcamento_AB C_2026-12-17_0905_3.pdf"]


def test_cliente_so_com_caracteres_invalidos(tmp_path):
    assert gerar_pdf(tmp_path, "Empresa", "???", LINHAS, D("0"), AGORA).name.startswith("orcamento_cliente_")


def test_muitas_linhas_quebram_pagina(tmp_path):
    linhas = [(Item(f"X{n}", "Item", D("1")), D("1"), D("0")) for n in range(80)]
    assert gerar_pdf(tmp_path, "Empresa", "Cli", linhas, D("0"), AGORA).read_bytes().count(b"/Type /Page\n") >= 2


def test_desconto_so_aparece_quando_ha():
    colunas, *corpo = montar_tabela(LINHAS)
    assert [c[0] for c in colunas] == ["Código", "Item", "Qtd", "Preço unit.", "Desc. %", "Subtotal"]
    assert corpo[1] == ("S001", "Mão de obra (hora)", "1,5", "R$ 80,00", "0%", "R$ 120,00")
    assert montar_resumo(LINHAS, D("5")) == [("Subtotal", "R$ 165,00"), ("Desconto geral (5%)", "- R$ 8,25"),
                                             ("Total", "R$ 156,75")]

    colunas, *corpo = montar_tabela(LINHAS[1:])
    assert [c[0] for c in colunas] == ["Código", "Item", "Qtd", "Preço unit.", "Subtotal"]
    assert corpo == [("S001", "Mão de obra (hora)", "1,5", "R$ 80,00", "R$ 120,00")]
    assert montar_resumo(LINHAS, D("0")) == [("Total", "R$ 165,00")]


def test_pdf_com_item_avulso_e_sem_desconto(tmp_path):
    linhas = [(Item("", "Conserto do portão", D("150")), D("1"), D("0"))]
    assert gerar_pdf(tmp_path, "Empresa", "Ana", linhas, D("0"), AGORA).read_bytes().startswith(b"%PDF")
