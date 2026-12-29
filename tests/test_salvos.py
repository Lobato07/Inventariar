import json
import sys
from datetime import datetime
from decimal import Decimal as D
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "inventariar"))
import salvos
from orcamento import Item

LINHAS = [[Item("C1", "Cabo ção", D("3.905")), D("1.5"), D("10")]]
AGORA = datetime(2026, 12, 22, 14, 10, 5)


def test_salvar_e_abrir_sem_perder_precisao(tmp_path):
    c = salvos.salvar(tmp_path / "salvos", "José", LINHAS, D("2.5"), agora=AGORA)
    o = salvos.abrir(c)
    assert (o.caminho, o.cliente, o.alterado_em, o.desconto_geral, o.linhas) == (c, "José", AGORA, D("2.5"), LINHAS)


def test_cliente_ligado_e_arquivo_de_versao_anterior(tmp_path):
    c = salvos.salvar(tmp_path, "Alice", LINHAS, D(0), agora=AGORA, id_cliente="x1", subcliente="Clara")
    o = salvos.abrir(c)
    assert (o.id_cliente, o.subcliente, o.titulo) == ("x1", "Clara", "Alice › Clara")
    dados = json.loads(c.read_text(encoding="utf-8"))
    del dados["id_cliente"], dados["subcliente"]  # como a 1.3.0 gravava
    c.write_text(json.dumps(dados), encoding="utf-8")
    o = salvos.abrir(c)
    assert (o.id_cliente, o.subcliente, o.titulo) == ("", "", "Alice")


def test_nao_sobrescreve_outro_mas_atualiza_o_mesmo(tmp_path):
    a = salvos.salvar(tmp_path, "A", LINHAS, D(0), agora=AGORA)
    b = salvos.salvar(tmp_path, "B", LINHAS, D(0), agora=AGORA)
    assert a != b
    assert salvos.salvar(tmp_path, "A2", LINHAS, D(0), caminho=a, agora=AGORA) == a
    assert {o.cliente for o in salvos.listar(tmp_path)[0]} == {"A2", "B"}


def test_listar_recentes_primeiro_e_ilegivel_preservado(tmp_path):
    salvos.salvar(tmp_path, "Velho", LINHAS, D(0), agora=datetime(2026, 1, 1))
    salvos.salvar(tmp_path, "Novo", LINHAS, D(0), agora=datetime(2026, 2, 1))
    ruins = {"a.json": "{quebrado", "b.json": "[]", "c.json": '{"formato": 99}'}
    for nome, texto in ruins.items():
        (tmp_path / nome).write_text(texto)
    lista, ilegiveis = salvos.listar(tmp_path)
    assert [o.cliente for o in lista] == ["Novo", "Velho"]
    assert sorted(ilegiveis) == sorted(ruins)
    assert (tmp_path / "a.json").read_text() == "{quebrado"


def test_valores_fora_da_faixa_sao_ilegiveis(tmp_path):
    c = salvos.salvar(tmp_path, "A", [[LINHAS[0][0], D(-1), D(0)]], D(0))
    with pytest.raises(ValueError):
        salvos.abrir(c)


def test_listar_pasta_inexistente(tmp_path):
    assert salvos.listar(tmp_path / "nada") == ([], [])
