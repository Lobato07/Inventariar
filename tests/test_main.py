"""Fluxo da tela, com as caixas de mensagem e a pasta de dados trocadas."""
import sys
import tkinter as tk
from datetime import date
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
                        "CLIENTES": tmp_path / "clientes", "ORCAMENTOS": tmp_path / "orc",
                        "SALVOS": tmp_path / "orc" / "salvos"}.items():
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


def janela_aberta(app):
    return next(w for w in app.root.winfo_children() if isinstance(w, main.JanelaItem))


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
    app.abrir_salvo(duplicar=True)  # askyesno: sim, usar os preços do cadastro
    assert app.cliente.get() == "" and app.alterado() and app.caminho is None
    assert app.total.cget("text") == "R$ 133,65" and app.linhas[0][0].nome == "Mão de obra (hora)"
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
    def falhar(*_, **__):
        raise OSError("disco cheio")
    erros = []
    monkeypatch.setattr(main.salvos, "salvar", falhar)
    monkeypatch.setattr(main.messagebox, "showerror", lambda _, texto, **k: erros.append(texto))
    app.cliente.set("Ana")
    adicionar(app, "P001")
    app.gerar()
    assert len(erros) == 1 and app.alterado()
    assert len(list(main.ORCAMENTOS.glob("*.pdf"))) == 1


@pytest.mark.parametrize("preco", ["", "-1", "1.500", "abc"])
def test_preco_da_linha(app, preco):
    app.cliente.set("Ana")
    adicionar(app, "P001", "3")
    adicionar(app, "S001")
    app.preco.set(preco)
    app.root.update()
    assert app.aviso_linha.cget("text") and not app.salvar() and app.campo_com_erro is app.campo_preco
    app.preco.set("95,50")
    assert app.total.cget("text") == "R$ 97,00"
    app.tabela.selection_set("0")
    app.root.update()
    assert app.preco.get() == "0,50" and app.linhas[1][0].preco == D("95.50")
    assert app.salvar() and app.itens["S001"].preco == D(80)
    assert app.salvos[0].linhas == app.linhas


def test_item_repetido_vai_para_a_linha_que_existe(app):
    adicionar(app, "P001", "3")
    adicionar(app, "S001")
    app.busca.set("P001")
    app.adicionar()
    app.root.update()
    assert len(app.linhas) == 2 and app.carregada == 0 and app.qtd.get() == "3"
    assert "já está no orçamento" in app.erro_busca.cget("text")
    app.remover()
    assert not app.erro_busca.cget("text")


def test_item_avulso(app, monkeypatch):
    for _ in range(2):  # sem código: pode repetir
        app.novo_avulso()
        janela = janela_aberta(app)
        assert list(janela.campos) == ["nome", "preco"]
        janela.salvar()
        assert janela.campos["nome"][2].cget("text")
        janela.campos["nome"][0].set("Conserto do portão")
        janela.campos["preco"][0].set("150")
        janela.salvar()
        app.root.update()
    assert app.total.cget("text") == "R$ 300,00" and "" not in app.itens
    app.cliente.set("Ana")
    app.gerar()
    assert len(list(main.ORCAMENTOS.glob("*.pdf"))) == 1
    linhas = app.linhas
    monkeypatch.setattr(main.messagebox, "askyesno", lambda *a, **k: pytest.fail("não deveria perguntar"))
    for duplicar in (False, True):
        escolher_salvo(app)
        app.abrir_salvo(duplicar)
        assert app.linhas == linhas
        app.salvo = app.estado()  # evita "Salvar antes?" ao fim


def test_duplicar_mantendo_os_precos(app, monkeypatch):
    perguntas = []
    monkeypatch.setattr(main.messagebox, "askyesno", lambda _, texto, **k: perguntas.append(texto))  # não
    app.cliente.set("Ana")
    adicionar(app, "P001", "2")
    app.preco.set("0,45")
    adicionar(app, "S001")
    assert app.salvar()
    escolher_salvo(app)
    app.abrir_salvo()
    assert not perguntas
    escolher_salvo(app)
    app.abrir_salvo(duplicar=True)
    assert len(perguntas) == 1 and "Parafuso 5mm: R$ 0,45 → R$ 0,50" in perguntas[0]
    assert "Mão de obra" not in perguntas[0] and app.linhas[0][0].preco == D("0.45")


def test_abrir_pasta_dos_pdfs(app, monkeypatch):
    abertas = []
    monkeypatch.setattr(main.os, "startfile", abertas.append)
    app.abrir_pasta()
    assert abertas == [main.ORCAMENTOS] and main.ORCAMENTOS.is_dir()


def test_tab_segue_a_ordem_da_tela(app):
    adicionar(app, "P001")
    ordem, campo = [], app.abas
    while campo is not app.campo_desc_geral and len(ordem) < 20:
        ordem.append(campo)
        campo = campo.tk_focusNext()
    posicoes = [ordem.index(c) for c in (app.campo_usuario, app.campo_busca, *app.campos_linha, app.botao_remover)]
    assert posicoes == sorted(posicoes)


def test_janela_de_item(app):
    app.novo_cadastro()
    janela = janela_aberta(app)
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


def cadastrar(app, nome, subclientes="", nascimento="", editar=None):
    if editar:
        app.tabela_clientes.selection_set(editar)
        app.editar_cliente()
    else:
        app.novo_cliente()
    janela = janela_aberta(app)
    for campo, texto in (("nome", nome), ("subclientes", subclientes), ("nascimento", nascimento)):
        janela.campos[campo][0].set(texto)
    janela.salvar()
    app.root.update()
    return app.tabela_clientes.selection()[0]


def orcar(app, cliente, subcliente=""):
    app.novo()
    app.cliente.set(cliente)
    app.subcliente.set(subcliente)
    adicionar(app, "P001")
    assert app.salvar()


def titulos(app):
    return sorted(app.tabela_salvos.set(i, "cliente") for i in app.tabela_salvos.get_children())


def test_filtrar_salvos_por_cliente_e_subcliente(app):
    orcar(app, "alice prado")  # antes do cadastro: ligado pelo nome
    cadastrar(app, "Alice Prado", "Clara, Pedro")
    orcar(app, "Alice Prado", "Clara")
    orcar(app, "Alice Prado", "Bento")  # subcliente fora do cadastro
    orcar(app, "Alice Prado Souza", "Clara")
    app.busca_salvos.set("Alice Prado")
    assert titulos(app) == ["Alice Prado › Bento", "Alice Prado › Clara", "alice prado"]
    assert app.opcoes_sub == ["Todos", "Bento", "Clara", "Pedro"]
    app.sub_salvos.set("Clara")
    assert titulos(app) == ["Alice Prado › Clara"]
    app.busca_salvos.set("souz")
    assert titulos(app) == ["Alice Prado Souza › Clara"]  # Clara também existe aqui
    app.sub_salvos.set("Todos")
    app.busca_salvos.set("")
    assert len(titulos(app)) == 4


def test_renomear_e_excluir_cliente_mantem_os_orcamentos(app):
    id = cadastrar(app, "Alice", "Clara")
    orcar(app, "Alice", "Clara")
    cadastrar(app, "Alice Prado", "Clara", editar=id)
    assert (app.cliente.get(), app.subcliente.get()) == ("Alice Prado", "Clara") and not app.alterado()
    assert titulos(app) == ["Alice Prado › Clara"]
    escolher_salvo(app)
    app.abrir_salvo()
    assert app.cliente.get() == "Alice Prado" and not app.alterado()

    app.tabela_clientes.selection_set(id)
    app.excluir_cliente()
    assert not app.clientes and len(app.salvos) == 1 and app.salvos[0].subcliente == "Clara"
    assert app.subcliente.get() == "Clara" and not app.alterado()


def test_trocar_de_cliente_limpa_o_subcliente(app):
    cadastrar(app, "Alice", "Clara")
    cadastrar(app, "Bia", "Caio")
    app.cliente.set("Alice")
    app.subcliente.set("Clara")
    app.cliente.set("Bia")
    assert app.subcliente.get() == "" and app.sugerir_subclientes() == ["Caio"]
    app.subcliente.set("Caio")
    app.cliente.set("Sem cadastro")
    assert app.subcliente.get() == "" and app.sugerir_subclientes() == []


def test_aviso_de_aniversario(app):
    hoje = date.today()
    cadastrar(app, "Alice Prado", nascimento=f"01/{hoje.month:02}/1980")
    cadastrar(app, "Bia", nascimento=f"01/{hoje.month % 12 + 1:02}/1980")
    app.cliente.set("Alice Prado")
    assert app.erro_cliente.cget("text") == "Alice faz aniversário este mês (dia 1)"
    assert app.desc_geral.get() == "0"
    app.cliente.set("Bia")
    assert app.erro_cliente.cget("text") == ""


def test_duplicar_limpa_cliente_e_subcliente(app):
    orcar(app, "Alice", "Clara")
    escolher_salvo(app)
    app.abrir_salvo(duplicar=True)
    assert app.cliente.get() == app.subcliente.get() == ""
    app.salvo = app.estado()


def test_lista_de_clientes_sugere_pelo_que_foi_digitado(app):
    cadastrar(app, "Érica")
    cadastrar(app, "Bia")
    for texto, esperado in (("", ["Bia", "Érica"]), ("eri", ["Érica"]), ("Bia", ["Bia", "Érica"]),
                            ("zzz", ["Bia", "Érica"])):
        app.cliente.set(texto)
        assert app.sugerir_clientes() == esperado


def test_escolher_todos_limpa_o_filtro_de_cliente(app):
    orcar(app, "Alice")
    orcar(app, "Bia")
    app.busca_salvos.set("Bia")
    assert titulos(app) == ["Bia"]
    app.campo_filtro_cliente.set("Todos")
    app.campo_filtro_cliente.event_generate("<<ComboboxSelected>>")
    app.root.update()
    assert app.busca_salvos.get() == "" and titulos(app) == ["Alice", "Bia"]


def test_verificar_atualizacao_ao_abrir_e_pelo_botao(app, monkeypatch):
    avisos, ofertas, abertos = [], [], []
    monkeypatch.setattr(main.messagebox, "showinfo", lambda _, texto, **k: avisos.append(texto))
    monkeypatch.setattr(main.messagebox, "askyesno", lambda _, texto, **k: avisos.append(texto) or True)
    monkeypatch.setattr(main.os, "startfile", abertos.append)
    monkeypatch.setattr(app, "oferecer_atualizacao", ofertas.append)
    for resultado in (None, OSError("sem rede")):  # ao abrir: sem incomodar
        app.ao_verificar(resultado, avisar=False)
    assert not avisos and not ofertas
    app.ao_verificar(None, avisar=True)
    assert "mais recente" in avisos.pop()
    app.ao_verificar(OSError("sem rede"), avisar=True)
    assert "sem rede" in avisos.pop() and abertos == [main.atualizacao.PAGINA]
    app.ao_verificar(("9.0.0", "url"), avisar=False)
    assert ofertas == [("9.0.0", "url")] and not avisos


def test_botao_de_atualizacao_espera_a_verificacao(app, monkeypatch):
    tarefas = []
    monkeypatch.setattr(app, "em_segundo_plano", lambda tarefa, depois: tarefas.append((tarefa, depois)))
    monkeypatch.setattr(main.messagebox, "showinfo", lambda *a, **k: None)
    app.ao_verificar(None, avisar=False)
    app.botao_atualizacao.invoke()
    app.botao_atualizacao.invoke()  # desativado: não verifica duas vezes ao mesmo tempo
    assert len(tarefas) == 1
    tarefa, depois = tarefas[0]
    depois(tarefa())
    assert app.botao_atualizacao.instate(["!disabled"])
