import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "inventariar"))
import clientes  # noqa: E402
from orcamento import ErroCampo  # noqa: E402


def validar(nome="Alice Prado", telefone="", nascimento="", cpf="", rg="", cep="", endereco="", subclientes="", id=""):
    return clientes.validar_cliente(nome, telefone, nascimento, cpf, rg, cep, endereco, subclientes, id)


def test_validar_formata_e_so_o_nome_e_obrigatorio():
    c = validar("  Alice   Prado ", "(53) 9 9999-0000", "12121980", "12345678909", "1.234-X", "96010000",
                "Rua A, 10", "Clara, Pedro; clára,, ")
    assert c == clientes.Cliente("Alice Prado", "(53) 9 9999-0000", date(1980, 12, 12), "123.456.789-09", "1.234-X",
                                 "96010-000", "Rua A, 10", ("Clara", "Pedro"))
    assert validar(nascimento="1/2/1980").nascimento == date(1980, 2, 1)
    assert validar() == clientes.Cliente("Alice Prado")


@pytest.mark.parametrize("campo, valor", [
    ("nome", " "), ("cpf", "123"), ("cep", "9601"), ("nascimento", "31/02/1980"), ("nascimento", "12/12/80"),
    ("nascimento", "01/01/2999"), ("nascimento", "abc"), ("nascimento", "01/01/0001")])
def test_campo_invalido(campo, valor):
    with pytest.raises(ErroCampo) as e:
        validar(**{campo: valor})
    assert e.value.campo == campo


def test_salvar_listar_editar_excluir(tmp_path):
    pasta = tmp_path / "clientes"
    assert clientes.listar(pasta) == ({}, [])
    b = clientes.salvar(pasta, validar("Érica", nascimento="12/12/1980", subclientes="Clara"))
    a = clientes.salvar(pasta, validar("ana"))
    assert list(clientes.listar(pasta)[0].values()) == [a, b]  # ordem alfabética, sem contar acentos
    with pytest.raises(ErroCampo) as e:
        clientes.salvar(pasta, validar("ERICA"))
    assert e.value.campo == "nome"
    novo = clientes.salvar(pasta, validar("Erica Souza", id=b.id))
    assert clientes.listar(pasta)[0] == {a.id: a, b.id: novo}
    clientes.excluir(pasta, a.id)
    assert list(clientes.listar(pasta)[0]) == [b.id]


def test_ilegivel_e_preservado(tmp_path):
    ruins = {"a.json": "{quebrado", "b.json": "[]", "c.json": '{"nome": "X", "nascimento": "ontem"}',
             "d.json": '{"nome": ""}'}
    for nome, texto in ruins.items():
        (tmp_path / nome).write_text(texto)
    (tmp_path / "e.json").write_bytes(b"\xff\xfe")
    bom = clientes.salvar(tmp_path, validar())
    lidos, ilegiveis = clientes.listar(tmp_path)
    assert lidos == {bom.id: bom} and sorted(ilegiveis) == [*ruins, "e.json"]
    assert (tmp_path / "a.json").read_text() == "{quebrado"


def test_aniversario_no_mes():
    c = validar(nascimento="29/02/1980")
    assert c.faz_aniversario(date(2027, 2, 1)) and not c.faz_aniversario(date(2027, 3, 1))
    assert not validar().faz_aniversario(date(2027, 2, 1))
