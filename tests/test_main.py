"""Fluxo da tela, com as caixas de mensagem e a pasta de dados trocadas."""
import sys
import tkinter as tk
from decimal import Decimal as D
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "inventariar"))
import main  # noqa: E402


@pytest.fixture(scope="module")
def tk_root():  # um só Tk: criar vários no mesmo processo falha às vezes no Windows
    root = tk.Tk()
    root.withdraw()

    def falhar(tipo, erro, tb):
        pytest.fail(repr(erro))
    root.report_callback_exception = falhar
    yield root
    root.destroy()


@pytest.fixture
def app(tk_root, tmp_path, monkeypatch):
    for nome, valor in {"ITENS": tmp_path / "itens.txt", "CONFIG": tmp_path / "config.txt",
                        "ORCAMENTOS": tmp_path / "orc", "SALVOS": tmp_path / "orc" / "salvos"}.items():
        monkeypatch.setattr(main, nome, valor)
    monkeypatch.setattr(main.atualizacao, "verificar", lambda _: None)
    monkeypatch.setattr(main.os, "startfile", lambda _: None)
    monkeypatch.setattr(main.messagebox, "askyesno", lambda *a, **k: True)

    def inesperado(*args, **_):
        pytest.fail(f"mensagem inesperada: {args}")
    for nome in ("showerror", "showwarning", "askyesnocancel"):
        monkeypatch.setattr(main.messagebox, nome, inesperado)
    root = tk.Toplevel(tk_root)
    app = main.App(root)
    root.update()
    yield app
    root.destroy()


def adicionar(app, termo, qtd="1"):
    app.busca.set(termo)
    app.adicionar()
    app.qtd.set(qtd)
    app.root.update()


def escolher_salvo(app, n=0):
    app.tabela_salvos.selection_set(str(n))
    app.root.update()


def test_salvar_reabrir_duplicar_excluir(app):
    adicionar(app, "S001", "1,5")
    app.desc.set("10")
    assert app.total.cget("text") == "R$ 108,00"
    app.cliente.set("Ana")
    assert app.alterado() and app.salvar() and not app.alterado()

    app.novo()
    assert app.linhas == [] and app.cliente.get() == ""
    # mudar o preço no cadastro não muda o orçamento salvo
    main.gravar_item(main.ITENS, main.validar_item("S001", "Outro nome", "99"), "S001")
    app.recarregar()
    escolher_salvo(app)
    app.abrir_salvo()
    assert app.total.cget("text") == "R$ 108,00" and app.cliente.get() == "Ana" and not app.alterado()

    escolher_salvo(app)
    app.abrir_salvo(duplicar=True)
    assert app.cliente.get() == "" and app.alterado() and app.caminho is None
    app.cliente.set("Bia")
    assert app.salvar() and len(app.salvos) == 2

    escolher_salvo(app, [o.cliente for o in app.salvos].index("Bia"))
    app.excluir_salvo()
    assert [o.cliente for o in app.salvos] == ["Ana"]
    assert app.alterado() and app.linhas  # continua na tela, como não salvo


@pytest.mark.parametrize("qtd", ["", "0", "abc", "1e40"])
def test_qtd_invalida_bloqueia_salvar_e_pdf(app, qtd):
    app.cliente.set("Ana")
    adicionar(app, "P001", qtd)
    assert app.aviso_linha.cget("text")
    assert not app.salvar()
    app.gerar()
    assert not main.ORCAMENTOS.exists()
    app.qtd.set("2")
    app.gerar()
    assert len(list(main.ORCAMENTOS.glob("*.pdf"))) == 1 and len(app.salvos) == 1


def test_trocar_de_linha_nao_mistura_valores(app):
    adicionar(app, "P001", "3")
    adicionar(app, "S001", "7")
    app.tabela.selection_set("0")
    app.root.update()
    assert app.qtd.get() == "3"
    app.remover()
    app.root.update()
    assert [(i.codigo, q) for i, q, _ in app.linhas] == [("S001", D(7))] and app.qtd.get() == "7"


def test_fechar_com_alteracoes(app, monkeypatch):
    adicionar(app, "P001")
    monkeypatch.setattr(main.messagebox, "askyesnocancel", lambda *a, **k: None)
    app.fechar()
    assert app.root.winfo_exists()  # cancelar
    monkeypatch.setattr(main.messagebox, "askyesnocancel", lambda *a, **k: True)
    app.fechar()
    assert app.root.winfo_exists() and app.erro_cliente.cget("text")  # sim, mas falta o cliente
    monkeypatch.setattr(main.messagebox, "askyesnocancel", lambda *a, **k: False)
    app.fechar()
    assert not app.root.winfo_exists()


def test_falha_ao_salvar_nao_impede_o_pdf(app, monkeypatch):
    def falhar(*_):
        raise OSError("disco cheio")
    erros = []
    monkeypatch.setattr(main.salvos, "salvar", falhar)
    monkeypatch.setattr(main.messagebox, "showerror", lambda _, texto, **k: erros.append(texto))
    app.cliente.set("Ana")
    adicionar(app, "P001")
    app.gerar()
    assert len(erros) == 1 and app.alterado()
    assert len(list(main.ORCAMENTOS.glob("*.pdf"))) == 1


def test_janela_de_item(app):
    app.novo_cadastro()
    janela = next(w for w in app.root.winfo_children() if isinstance(w, main.JanelaItem))
    for campo, texto in (("codigo", "P001"), ("nome", "Broca"), ("preco", "12,90")):
        janela.campos[campo][0].set(texto)
    janela.salvar()
    assert "já está em uso" in janela.campos["codigo"][2].cget("text")
    janela.campos["codigo"][0].set("B1")
    janela.salvar()
    app.root.update()
    assert app.item_cadastro().codigo == "B1"
    app.excluir_cadastro()
    assert "B1" not in app.itens
