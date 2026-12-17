import sys
from decimal import Decimal as D
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "inventariar"))
from orcamento import (EXEMPLO, buscar, carregar_itens, formatar_brl, formatar_numero,  # noqa: E402
                       subtotal_linha, totais)


def test_cria_arquivo_exemplo_se_nao_existir(tmp_path):
    arq = tmp_path / "itens.txt"
    itens, avisos = carregar_itens(arq)
    assert arq.read_text(encoding="utf-8") == EXEMPLO
    assert list(itens) == ["P001", "S001"]
    assert itens["P001"].preco == D("0.50")
    assert avisos == []


def test_ignora_comentario_vazia_invalida_e_duplicada(tmp_path):
    arq = tmp_path / "itens.txt"
    arq.write_text(
        "# comentario\n\nA1;Cabo;10.5\nsem preco\nB1;Fio;abc\nA1;Outro;1\nC1;;3\nD1;Neg;-1\n",
        encoding="utf-8",
    )
    itens, avisos = carregar_itens(arq)
    assert list(itens) == ["A1"]
    assert itens["A1"].nome == "Cabo" and itens["A1"].preco == D("10.5")
    assert [a.split(" ")[1] for a in avisos] == ["4", "5", "6", "7", "8"]
    assert "repetido" in avisos[2]


def test_le_arquivo_ansi_e_com_bom(tmp_path):
    arq = tmp_path / "itens.txt"
    arq.write_text("X1;Mão de obra;1,00\n", encoding="cp1252")
    assert carregar_itens(arq)[0]["X1"].nome == "Mão de obra"
    arq.write_text("X1;Mão de obra;1,00\n", encoding="utf-8-sig")
    assert list(carregar_itens(arq)[0]) == ["X1"]


def test_buscar_por_codigo_ou_nome_sem_maiusculas(tmp_path):
    itens, _ = carregar_itens(tmp_path / "itens.txt")
    assert [i.codigo for i in buscar(itens, "p00")] == ["P001"]
    assert [i.codigo for i in buscar(itens, "MÃO")] == ["S001"]
    assert len(buscar(itens, "")) == 2


def test_subtotal_linha_com_desconto_e_qtd_fracionada():
    assert subtotal_linha(D("80"), D("1.5")) == D("120.00")
    assert subtotal_linha(D("10"), D("3"), D("10")) == D("27.00")
    assert subtotal_linha(D("0.125"), D("1")) == D("0.13")  # ROUND_HALF_UP


@pytest.mark.parametrize("qtd,desc", [(D("0"), D("0")), (D("-1"), D("0")),
                                      (D("1"), D("-1")), (D("1"), D("100.01"))])
def test_subtotal_linha_rejeita_valores_invalidos(qtd, desc):
    with pytest.raises(ValueError):
        subtotal_linha(D("1"), qtd, desc)


def test_totais_com_desconto_geral():
    linhas = [(D("10"), D("3"), D("10")), (D("80"), D("1.5"), D("0"))]
    assert totais(linhas, D("5")) == (D("147.00"), D("7.35"), D("139.65"))
    assert totais([], D("0")) == (D("0"), D("0.00"), D("0.00"))
    with pytest.raises(ValueError):
        totais(linhas, D("101"))


def test_formatar_brl():
    assert formatar_brl(D("1234.5")) == "R$ 1.234,50"
    assert formatar_brl(D("1234567.891")) == "R$ 1.234.567,89"
    assert formatar_brl(D("0")) == "R$ 0,00"


def test_formatar_numero():
    assert [formatar_numero(D(x)) for x in ("1.50", "10", "100", "0.25")] == ["1,5", "10", "100", "0,25"]
