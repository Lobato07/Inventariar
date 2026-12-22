import sys
from decimal import Decimal as D
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "inventariar"))
import orcamento  # noqa: E402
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


# cadastro de itens

ARQ = "# meus itens\n\nP001;Parafuso;0,50\nlinha ruim\nP001;Repetido;9\nS001;Serviço;80,00\n"


@pytest.fixture
def arq(tmp_path):
    c = tmp_path / "itens.txt"
    c.write_text(ARQ, encoding="utf-8")
    return c


def test_incluir_item_preserva_o_resto(arq):
    orcamento.gravar_item(arq, orcamento.validar_item(" N1 ", "Novo  item", "1500,00"))
    assert arq.read_text(encoding="utf-8") == ARQ + "N1;Novo item;1500,00\n"
    assert not list(arq.parent.glob("*.tmp"))


def test_editar_muda_so_a_primeira_ocorrencia(arq):
    orcamento.gravar_item(arq, orcamento.validar_item("P002", "Porca", "2"), "P001")
    assert arq.read_text(encoding="utf-8") == ARQ.replace("P001;Parafuso;0,50", "P002;Porca;2")


def test_excluir_remove_repetidos(arq):
    orcamento.excluir_item(arq, "P001")
    assert arq.read_text(encoding="utf-8") == "# meus itens\n\nlinha ruim\nS001;Serviço;80,00\n"


def test_codigo_em_uso_e_item_sumido(arq):
    item = orcamento.validar_item("S001", "X", "1")
    for antigo in (None, "P001"):
        with pytest.raises(orcamento.ErroCampo) as e:
            orcamento.gravar_item(arq, item, antigo)
        assert e.value.campo == "codigo"
    with pytest.raises(ValueError):
        orcamento.gravar_item(arq, orcamento.validar_item("Z", "X", "1"), "SUMIU")
    assert arq.read_text(encoding="utf-8") == ARQ


@pytest.mark.parametrize("dados,campo", [
    (("", "a", "1"), "codigo"), (("#1", "a", "1"), "codigo"), (("a;b", "a", "1"), "codigo"),
    (("a", " ", "1"), "nome"), (("a", "x;y", "1"), "nome"),
    (("a", "a", ""), "preco"), (("a", "a", "-1"), "preco"), (("a", "a", "1.500"), "preco"),
    (("a", "a", "1.500,00"), "preco"), (("a", "a", "1e40"), "preco")])
def test_validar_item(dados, campo):
    with pytest.raises(orcamento.ErroCampo) as e:
        orcamento.validar_item(*dados)
    assert e.value.campo == campo


def test_gravar_em_arquivo_ansi(tmp_path):
    c = tmp_path / "itens.txt"
    c.write_bytes("A1;Serviço;1\n".encode("cp1252"))
    orcamento.gravar_item(c, orcamento.validar_item("B1", "Peça", "2"))
    assert [i.nome for i in orcamento.carregar_itens(c)[0].values()] == ["Serviço", "Peça"]


def test_valor_grande_demais_e_valueerror():
    with pytest.raises(ValueError):
        orcamento.subtotal_linha(D("0.5"), D("1e40"))


def test_ler_preco():
    assert orcamento.ler_preco(" 1500,00 ") == D("1500") and orcamento.ler_preco("0") == 0
    for texto in ("", " ", "-1", "1.500", "1.500,00", "abc", "1e40"):
        with pytest.raises(orcamento.ErroCampo) as e:
            orcamento.ler_preco(texto)
        assert e.value.campo == "preco"


def test_validar_avulso():
    assert orcamento.validar_avulso(" Conserto;  portão ", "150") == orcamento.Item("", "Conserto; portão", D(150))
    for dados, campo in ((("  ", "1"), "nome"), (("a", ""), "preco")):
        with pytest.raises(orcamento.ErroCampo) as e:
            orcamento.validar_avulso(*dados)
        assert e.value.campo == campo


@pytest.mark.parametrize("valor, texto", [("0.50", "0,50"), ("1E+3", "1000"), ("0.005", "0,005")])
def test_texto_preco_vai_e_volta(valor, texto):
    assert orcamento.texto_preco(D(valor)) == texto
    assert orcamento.ler_preco(texto) == D(valor)
