"""Inventariar: tela para montar orçamentos e gerar PDF."""
import os
import subprocess
import sys
import threading
import tkinter as tk
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from tkinter import messagebox, ttk

from PIL import Image, ImageTk

from orcamento import (ErroCampo, buscar, carregar_itens, excluir_item, formatar_brl, formatar_numero,
                       gravar_item, ler_decimal, ler_preco, subtotal_linha, texto_preco, totais, validar_avulso,
                       validar_item)
import atualizacao
import salvos
from pdf import gerar_pdf
from versao import VERSAO

# instalado: arquivos ao lado do .exe; em desenvolvimento: ao lado deste arquivo
PASTA = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
ITENS = PASTA / "itens.txt"
CONFIG = PASTA / "config.txt"
ORCAMENTOS = PASTA / "orcamentos"
SALVOS = ORCAMENTOS / "salvos"
TITULO = "Inventariar"
ICONE = Path(__file__).with_name("icone.ico")

DESTAQUE, DESTAQUE_ESCURO, FUNDO, PAINEL = "#1b3a9c", "#142c78", "#f3f5fb", "#ffffff"
BORDA, CABECALHO, SELECAO = "#c9d1e6", "#e9edf8", "#fff1b8"
TEXTO, TEXTO_SUAVE, DESATIVADO, ERRO = "#16203a", "#4a5573", "#8590ab", "#b3261e"
FAIXA, FAIXA_SUAVE = "#ffd23f", "#3d3a1c"  # rodapé com o total
FONTE = "Segoe UI"


def ler_usuario():
    """Nome do usuário/empresa: primeira linha do config.txt que não é comentário."""
    if not CONFIG.exists():
        salvar_usuario("Minha Empresa")
    for linha in CONFIG.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        if linha.strip() and not linha.strip().startswith("#"):
            return linha.strip()
    return ""


def salvar_usuario(nome):
    CONFIG.write_text(f"# Nome que aparece no PDF\n{nome}\n", encoding="utf-8")


def aplicar_estilo(root):
    """Cores e fontes do app. Retorna px(n), que ajusta n pixels à escala do Windows."""
    escala = root.winfo_fpixels("1i") / 96

    def px(n):
        return round(n * escala)

    root.configure(bg=FUNDO)
    e = ttk.Style(root)
    e.theme_use("clam")
    e.configure(".", background=FUNDO, foreground=TEXTO, font=(FONTE, 10), bordercolor=BORDA,
                lightcolor=PAINEL, darkcolor=PAINEL, troughcolor=CABECALHO, focuscolor=DESTAQUE,
                selectbackground=DESTAQUE, selectforeground=PAINEL)
    e.configure("Suave.TLabel", foreground=TEXTO_SUAVE, font=(FONTE, 9))
    e.configure("Erro.TLabel", foreground=ERRO, font=(FONTE, 9))
    e.configure("Negrito.TLabel", font=(FONTE, 10, "bold"))
    e.configure("Marca.TLabel", background=PAINEL, foreground=DESTAQUE, font=(FONTE, 12, "bold"))
    e.configure("Faixa.TFrame", background=FAIXA)
    e.configure("Faixa.TLabel", background=FAIXA)
    e.configure("SuaveFaixa.TLabel", background=FAIXA, foreground=FAIXA_SUAVE, font=(FONTE, 9))
    e.configure("ErroFaixa.TLabel", background=FAIXA, foreground=ERRO, font=(FONTE, 9))
    e.configure("Total.TLabel", background=FAIXA, foreground=DESTAQUE, font=(FONTE, 20, "bold"))

    e.configure("TEntry", fieldbackground=PAINEL, padding=px(5), insertcolor=TEXTO)
    e.map("TEntry", bordercolor=[("focus", DESTAQUE)], lightcolor=[("focus", DESTAQUE)],
          fieldbackground=[("disabled", CABECALHO)], foreground=[("disabled", TEXTO_SUAVE)])
    e.configure("TButton", background=PAINEL, padding=(px(12), px(6)), relief="solid", borderwidth=1)
    e.map("TButton", background=[("disabled", FUNDO), ("active", SELECAO)],
          foreground=[("disabled", DESATIVADO)], bordercolor=[("focus", DESTAQUE)])
    e.configure("Principal.TButton", background=DESTAQUE, foreground=PAINEL, bordercolor=DESTAQUE,
                lightcolor=DESTAQUE, darkcolor=DESTAQUE, focuscolor=PAINEL, font=(FONTE, 10, "bold"))
    e.map("Principal.TButton", background=[("disabled", CABECALHO), ("active", DESTAQUE_ESCURO)],
          foreground=[("disabled", DESATIVADO)], bordercolor=[("disabled", BORDA), ("focus", TEXTO)],
          lightcolor=[("disabled", CABECALHO)], darkcolor=[("disabled", CABECALHO)])

    e.configure("TNotebook", background=PAINEL, tabmargins=(px(156), px(6), px(8), 0))
    e.configure("TNotebook.Tab", background=PAINEL, foreground=TEXTO_SUAVE, padding=(px(16), px(7)))
    e.map("TNotebook.Tab", background=[("selected", DESTAQUE), ("active", SELECAO)],
          foreground=[("selected", PAINEL)], lightcolor=[("selected", DESTAQUE)],
          focuscolor=[("selected", PAINEL)], padding=[("selected", (px(16), px(7)))])

    e.configure("Treeview", background=PAINEL, fieldbackground=PAINEL, rowheight=px(32))
    e.configure("Catalogo.Treeview", rowheight=px(46))
    e.map("Treeview", background=[("selected", SELECAO)], foreground=[("selected", TEXTO)])
    e.configure("Treeview.Heading", background=CABECALHO, foreground=TEXTO_SUAVE, relief="flat",
                font=(FONTE, 9, "bold"), padding=px(6))
    e.map("Treeview.Heading", background=[("active", CABECALHO)])
    e.configure("TScrollbar", background=BORDA, arrowcolor=TEXTO_SUAVE, gripcount=0)
    e.map("TScrollbar", background=[("disabled", CABECALHO)], arrowcolor=[("disabled", BORDA)])
    return px


def criar_tabela(pai, px, colunas, estilo="Treeview", **opcoes):
    """Tabela com barra de rolagem. colunas: {id: (título, largura, alinhamento)}. Retorna (quadro, tabela)."""
    quadro = ttk.Frame(pai)
    tabela = ttk.Treeview(quadro, columns=list(colunas), selectmode="browse", style=estilo,
                          **{"show": "headings", "height": 4, **opcoes})
    for col, (titulo, largura, lado) in colunas.items():
        tabela.heading(col, text=titulo, anchor=lado)
        tabela.column(col, width=px(largura), minwidth=px(40), anchor=lado, stretch=lado == "w")
    barra = ttk.Scrollbar(quadro, orient="vertical", command=tabela.yview)
    tabela.configure(yscrollcommand=barra.set)
    barra.pack(side="right", fill="y")
    tabela.pack(side="left", fill="both", expand=True)
    return quadro, tabela


def criar_campo(pai, rotulo, var, largura=20, faixa=False):
    """Rótulo, campo e espaço para o erro, um embaixo do outro. Retorna (quadro, campo, erro)."""
    sufixo = "Faixa" if faixa else ""
    quadro = ttk.Frame(pai, style="Faixa.TFrame" if faixa else "TFrame")
    ttk.Label(quadro, text=rotulo, style=f"Suave{sufixo}.TLabel").pack(anchor="w")
    campo = ttk.Entry(quadro, textvariable=var, width=largura, font=(FONTE, 10))
    campo.pack(fill="x")
    erro = ttk.Label(quadro, style=f"Erro{sufixo}.TLabel")
    erro.pack(anchor="w")
    return quadro, campo, erro


def focar(campo):
    campo.focus_set()
    campo.selection_range(0, "end")


def marcar(tabela, iid):
    """Seleciona a linha e a deixa visível."""
    tabela.selection_set(iid)
    tabela.focus(iid)
    tabela.see(iid)


class JanelaItem(tk.Toplevel):
    """Pede os dados de um item. campos: (nome, rótulo, texto inicial).

    confirmar(*textos) devolve o Item, e o ErroCampo dela aparece junto ao campo.
    depois(Item) roda com a janela já fechada.
    """

    def __init__(self, app, titulo, botao, campos, confirmar, depois):
        super().__init__(app.root, bg=FUNDO, padx=app.px(18), pady=app.px(14))
        self.withdraw()
        self.confirmar, self.depois = confirmar, depois
        self.title(titulo)
        self.resizable(False, False)
        self.transient(app.root)
        self.campos = {}  # nome do campo: (variável, campo, erro)
        for nome, rotulo, texto in campos:
            var = tk.StringVar(self, value=texto)
            quadro, campo, erro = criar_campo(self, rotulo, var, largura=44)
            quadro.pack(fill="x")
            self.campos[nome] = (var, campo, erro)
        botoes = ttk.Frame(self)
        botoes.pack(fill="x", pady=(app.px(6), 0))
        ttk.Button(botoes, text=botao, style="Principal.TButton", command=self.salvar).pack(side="right")
        ttk.Button(botoes, text="Cancelar", command=self.destroy).pack(side="right", padx=app.px(8))
        self.bind("<Return>", self.ao_teclar_enter)
        self.bind("<Escape>", lambda _: self.destroy())
        self.update_idletasks()
        x = app.root.winfo_rootx() + (app.root.winfo_width() - self.winfo_reqwidth()) // 2
        y = app.root.winfo_rooty() + app.px(100)
        self.geometry(f"+{max(x, 0)}+{y}")
        self.deiconify()
        self.wait_visibility()
        self.grab_set()
        focar(self.campos[campos[0][0]][1])

    def ao_teclar_enter(self, evento):
        if isinstance(evento.widget, ttk.Button):
            evento.widget.invoke()
        else:
            self.salvar()

    def salvar(self):
        for _, _, erro in self.campos.values():
            erro.config(text="")
        try:
            item = self.confirmar(*(var.get() for var, _, _ in self.campos.values()))
        except ErroCampo as e:
            _, campo, erro = self.campos[e.campo]
            erro.config(text=str(e))
            return focar(campo)
        except (OSError, ValueError) as e:
            return messagebox.showerror(TITULO, f"Não foi possível salvar o item:\n{e}", parent=self)
        self.destroy()
        self.depois(item)


class App:
    def __init__(self, root):
        self.root = root
        self.px = aplicar_estilo(root)
        self.itens, self.filtrados, self.cadastro = {}, [], []
        self.linhas = []        # [Item, qtd, desconto %]
        self.carregada = None   # índice da linha que está nos campos Preço, Qtd e Desc.
        self.caminho = None     # arquivo do orçamento aberto (None: ainda não salvo)
        self.salvo = None       # estado() no último salvamento
        self.salvos, self.salvos_visiveis = [], []

        self.abas = ttk.Notebook(root)
        self.abas.pack(fill="both", expand=True)
        lado = self.px(26)
        self.logo = ImageTk.PhotoImage(Image.open(ICONE).resize((lado, lado), Image.LANCZOS), master=root)
        ttk.Label(self.abas, image=self.logo, text=f" {TITULO}", compound="left", style="Marca.TLabel").place(
            x=self.px(14), y=self.px(7))
        for titulo, montar in (("Orçamento", self.montar_orcamento), ("Orçamentos salvos", self.montar_salvos),
                               ("Itens", self.montar_itens)):
            aba = ttk.Frame(self.abas, padding=self.px(14))
            self.abas.add(aba, text=titulo)
            montar(aba)

        try:
            self.usuario.set(ler_usuario())
        except OSError as e:
            self.erro(f"Não foi possível abrir {CONFIG}:\n{e}\n\n"
                      "Instale o Inventariar numa pasta onde você possa salvar arquivos (ex.: Documentos).")
        self.recarregar()
        self.listar_salvos()
        self.redesenhar()
        root.protocol("WM_DELETE_WINDOW", self.fechar)
        self.em_segundo_plano(lambda: atualizacao.verificar(VERSAO), self.oferecer_atualizacao)

    # montagem das telas

    def montar_orcamento(self, aba):
        px = self.px
        aba.configure(padding=0)  # a faixa do total vai de ponta a ponta
        rodape = ttk.Frame(aba, style="Faixa.TFrame", padding=(px(14), px(8)))
        rodape.pack(side="bottom", fill="x")  # antes do resto para nunca sumir quando a janela diminui
        aba = ttk.Frame(aba, padding=(px(14), px(14), px(14), 0))
        aba.pack(fill="both", expand=True)
        rodape.lift()  # Tab passa por ele por último
        topo = ttk.Frame(aba)
        topo.pack(fill="x")
        self.usuario, self.cliente = tk.StringVar(), tk.StringVar()
        quadro, self.campo_usuario, self.erro_usuario = criar_campo(topo, "Seu nome / empresa", self.usuario)
        quadro.pack(side="left", fill="x", expand=True)
        quadro, self.campo_cliente, self.erro_cliente = criar_campo(topo, "Cliente", self.cliente)
        quadro.pack(side="left", fill="x", expand=True, padx=px(10))
        novo = ttk.Frame(topo)
        novo.pack(side="left", anchor="n")
        ttk.Label(novo, style="Suave.TLabel").pack()  # alinha o botão com os campos
        ttk.Button(novo, text="Novo orçamento", command=self.novo).pack()
        self.usuario.trace_add("write", lambda *_: self.erro_usuario.config(text=""))
        self.cliente.trace_add("write", lambda *_: self.ao_mudar_cliente())

        self.desc_geral = tk.StringVar(value="0")
        quadro, self.campo_desc_geral, self.erro_desc_geral = criar_campo(
            rodape, "Desconto geral %", self.desc_geral, largura=14, faixa=True)
        quadro.pack(side="left")
        self.desc_geral.trace_add("write", lambda *_: self.atualizar_totais())
        self.valores = []
        for rotulo in ("Subtotal", "Desconto"):
            quadro = ttk.Frame(rodape, style="Faixa.TFrame")
            quadro.pack(side="left", anchor="n", padx=(px(16), 0))
            ttk.Label(quadro, text=rotulo, style="SuaveFaixa.TLabel").pack(anchor="w")
            valor = ttk.Label(quadro, style="Faixa.TLabel")
            valor.pack(anchor="w", pady=(px(4), 0))
            self.valores.append(valor)
        ttk.Button(rodape, text="Gerar PDF", style="Principal.TButton", command=self.gerar).pack(side="right")
        ttk.Button(rodape, text="Salvar", command=self.salvar).pack(side="right", padx=px(8))
        quadro = ttk.Frame(rodape, style="Faixa.TFrame")
        quadro.pack(side="right", padx=px(10))
        self.situacao = ttk.Label(quadro, style="SuaveFaixa.TLabel")
        self.situacao.pack(anchor="e")
        self.total = ttk.Label(quadro, style="Total.TLabel")
        self.total.pack(anchor="e")

        esq = ttk.Frame(aba)
        esq.pack(side="left", fill="y", pady=(0, px(10)))
        self.busca = tk.StringVar()
        quadro, self.campo_busca, self.erro_busca = criar_campo(esq, "Buscar item (código ou nome)", self.busca)
        quadro.pack(fill="x")
        self.busca.trace_add("write", lambda *_: self.filtrar())
        botoes = ttk.Frame(esq)
        botoes.pack(side="bottom", fill="x", pady=(px(8), 0))
        for n, (texto, comando) in enumerate((("Adicionar", self.adicionar), ("Item avulso...", self.novo_avulso))):
            ttk.Button(botoes, text=texto, command=comando).grid(row=0, column=n, sticky="ew", padx=(px(8) * n, 0))
            botoes.columnconfigure(n, weight=1, uniform="botoes")
        quadro, self.lista = criar_tabela(esq, px, {"nome": ("", 200, "w"), "preco": ("", 95, "e")},
                                          estilo="Catalogo.Treeview", show="")
        quadro.pack(fill="both", expand=True)
        self.lista.bind("<Double-Button-1>", lambda e: self.lista.identify_row(e.y) and self.adicionar())
        self.lista.bind("<Return>", lambda _: self.adicionar())
        self.campo_busca.bind("<Return>", lambda _: self.adicionar())
        self.campo_busca.bind("<Down>", lambda _: self.lista.focus_set())

        dir_ = ttk.Frame(aba)
        dir_.pack(side="left", fill="both", expand=True, padx=(px(12), 0), pady=(px(4), px(10)))
        campos = ttk.Frame(dir_)
        campos.pack(side="bottom", fill="x", pady=(px(8), 0))
        self.aviso_linha = ttk.Label(campos)
        self.aviso_linha.pack(fill="x", pady=(0, px(4)))
        self.preco, self.qtd, self.desc = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.campos_linha = []
        for rotulo, var in (("Preço", self.preco), ("Qtd", self.qtd), ("Desc. %", self.desc)):
            ttk.Label(campos, text=rotulo, style="Suave.TLabel").pack(side="left")
            campo = ttk.Entry(campos, textvariable=var, width=8, font=(FONTE, 10))
            campo.pack(side="left", padx=(px(4), px(10)))
            var.trace_add("write", lambda *_: self.aplicar_linha())
            campo.bind("<Return>", lambda _: focar(self.campo_busca))
            self.campos_linha.append(campo)
        self.campo_preco, self.campo_qtd, _ = self.campos_linha
        self.botao_remover = ttk.Button(campos, text="Remover", command=self.remover)
        self.botao_remover.pack(side="right")
        quadro, self.tabela = criar_tabela(dir_, px, {
            "item": ("Item", 200, "w"), "qtd": ("Qtd", 60, "e"), "preco": ("Preço unit.", 100, "e"),
            "desc": ("Desc.", 60, "e"), "subtotal": ("Subtotal", 110, "e")})
        quadro.pack(fill="both", expand=True)
        self.tabela.bind("<<TreeviewSelect>>", lambda _: self.carregar_linha())
        self.tabela.bind("<Delete>", lambda _: self.remover())

    def montar_barra(self, aba, rotulo, var, botoes):
        """Busca à esquerda e botões à direita. Retorna os botões que dependem de uma linha selecionada."""
        barra = ttk.Frame(aba)
        barra.pack(fill="x")
        quadro, _, _ = criar_campo(barra, rotulo, var, largura=30)
        quadro.pack(side="left", fill="x", expand=True)
        dependentes = []
        for texto, comando, estilo, depende in botoes:
            coluna = ttk.Frame(barra)
            coluna.pack(side="left", anchor="n", padx=(self.px(8), 0))
            ttk.Label(coluna, style="Suave.TLabel").pack()  # alinha o botão com o campo
            botao = ttk.Button(coluna, text=texto, command=comando, style=estilo)
            botao.pack()
            if depende:
                dependentes.append(botao)
        return dependentes

    def montar_salvos(self, aba):
        self.busca_salvos = tk.StringVar()
        self.busca_salvos.trace_add("write", lambda *_: self.filtrar_salvos())
        self.botoes_salvos = self.montar_barra(aba, "Buscar por cliente", self.busca_salvos, (
            ("Excluir", self.excluir_salvo, "TButton", True),
            ("Duplicar", lambda: self.abrir_salvo(duplicar=True), "TButton", True),
            ("Abrir", self.abrir_salvo, "Principal.TButton", True)))
        rodape = ttk.Frame(aba)
        rodape.pack(side="bottom", fill="x", pady=(self.px(8), 0))
        ttk.Button(rodape, text="Abrir pasta dos PDFs", command=self.abrir_pasta).pack(side="right")
        self.aviso_salvos = ttk.Label(rodape, style="Suave.TLabel")
        self.aviso_salvos.pack(side="left")
        quadro, self.tabela_salvos = criar_tabela(aba, self.px, {
            "cliente": ("Cliente", 360, "w"), "data": ("Alterado em", 150, "e"),
            "itens": ("Itens", 70, "e"), "total": ("Total", 130, "e")})
        quadro.pack(fill="both", expand=True)
        self.tabela_salvos.bind("<<TreeviewSelect>>",
                                lambda _: self.habilitar(self.botoes_salvos, self.tabela_salvos.selection()))
        self.tabela_salvos.bind("<Double-Button-1>",
                                lambda e: self.tabela_salvos.identify_row(e.y) and self.abrir_salvo())
        self.tabela_salvos.bind("<Return>", lambda _: self.abrir_salvo())

    def montar_itens(self, aba):
        self.busca_itens = tk.StringVar()
        self.busca_itens.trace_add("write", lambda *_: self.filtrar_cadastro())
        self.botoes_itens = self.montar_barra(aba, "Buscar por código ou nome", self.busca_itens, (
            ("Excluir", self.excluir_cadastro, "TButton", True),
            ("Editar", self.editar_cadastro, "TButton", True),
            ("Novo item", self.novo_cadastro, "Principal.TButton", False)))
        rodape = ttk.Frame(aba)
        rodape.pack(side="bottom", fill="x", pady=(self.px(8), 0))
        ttk.Label(rodape, text="Para mudar muitos itens de uma vez, edite o arquivo e depois recarregue.",
                  style="Suave.TLabel").pack(side="left")
        ttk.Button(rodape, text="Recarregar", command=self.recarregar).pack(side="right")
        ttk.Button(rodape, text="Abrir itens.txt", command=self.editar_itens).pack(side="right", padx=self.px(8))
        quadro, self.tabela_itens = criar_tabela(aba, self.px, {
            "codigo": ("Código", 130, "w"), "nome": ("Nome", 420, "w"), "preco": ("Preço", 130, "e")})
        quadro.pack(fill="both", expand=True)
        self.tabela_itens.bind("<<TreeviewSelect>>",
                               lambda _: self.habilitar(self.botoes_itens, self.tabela_itens.selection()))
        self.tabela_itens.bind("<Double-Button-1>",
                               lambda e: self.tabela_itens.identify_row(e.y) and self.editar_cadastro())
        self.tabela_itens.bind("<Return>", lambda _: self.editar_cadastro())

    @staticmethod
    def habilitar(widgets, sim):
        for w in widgets:
            w.state(["!disabled" if sim else "disabled"])

    # atualização do app

    def em_segundo_plano(self, tarefa, depois):
        """Roda tarefa numa thread sem travar a tela; chama depois(resultado ou exceção) na thread da tela."""
        resultado = []

        def rodar():
            try:
                resultado.append(tarefa())
            except Exception as e:
                resultado.append(e)

        t = threading.Thread(target=rodar, daemon=True)
        t.start()

        def esperar():  # Tkinter só pode ser usado na thread principal
            if t.is_alive():
                self.root.after(300, esperar)
            else:
                depois(resultado[0])
        self.root.after(300, esperar)

    def oferecer_atualizacao(self, nova):
        if not nova:
            return
        versao, url = nova
        if not messagebox.askyesno(TITULO, f"Nova versão {versao} disponível (você usa a {VERSAO}).\n\n"
                                           "Atualizar agora? O Inventariar será fechado e aberto de novo.",
                                   parent=self.root):
            return
        self.root.config(cursor="watch")
        self.root.title(f"{TITULO} - baixando atualização...")
        self.em_segundo_plano(lambda: atualizacao.baixar(url), self.instalar_atualizacao)

    def instalar_atualizacao(self, instalador):
        self.root.config(cursor="")
        self.root.title(f"{TITULO} {VERSAO}")
        if isinstance(instalador, Exception):
            return self.erro(f"Não foi possível baixar a atualização:\n{instalador}\n\nTente de novo mais tarde.")
        if not self.pode_descartar():
            return
        subprocess.Popen([str(instalador), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS"])
        self.root.destroy()

    def erro(self, texto):
        messagebox.showerror(TITULO, texto, parent=self.root)

    # itens cadastrados

    def recarregar(self, avisar=True):
        try:
            self.itens, avisos = carregar_itens(ITENS)
        except OSError as e:
            self.itens, avisos = {}, []
            self.erro(f"Não foi possível abrir {ITENS}:\n{e}")
        self.filtrar()
        self.filtrar_cadastro()
        if avisos and avisar:
            extra = f"\n... e mais {len(avisos) - 15}" if len(avisos) > 15 else ""
            messagebox.showwarning(TITULO, "Problemas no itens.txt:\n\n" + "\n".join(avisos[:15]) + extra,
                                   parent=self.root)

    def editar_itens(self):
        subprocess.Popen(["notepad.exe", str(ITENS)])

    def filtrar(self):
        self.erro_busca.config(text="")
        self.filtrados = buscar(self.itens, self.busca.get())
        self.lista.delete(*self.lista.get_children())
        for n, i in enumerate(self.filtrados):
            self.lista.insert("", "end", iid=str(n), values=(f"{i.nome}\n{i.codigo}", formatar_brl(i.preco)))
        if self.filtrados and self.busca.get().strip():  # Enter na busca adiciona o primeiro resultado
            marcar(self.lista, "0")

    def filtrar_cadastro(self):
        self.cadastro = buscar(self.itens, self.busca_itens.get())
        self.tabela_itens.delete(*self.tabela_itens.get_children())
        for n, i in enumerate(self.cadastro):
            self.tabela_itens.insert("", "end", iid=str(n), values=(i.codigo, i.nome, formatar_brl(i.preco)))
        self.habilitar(self.botoes_itens, False)

    def selecionar_cadastro(self, codigo):
        if codigo not in [i.codigo for i in self.cadastro]:
            self.busca_itens.set("")  # a busca atual esconderia o item recém-salvo
        for n, i in enumerate(self.cadastro):
            if i.codigo == codigo:
                marcar(self.tabela_itens, str(n))
                self.tabela_itens.focus_set()

    def item_cadastro(self):
        sel = self.tabela_itens.selection()
        return self.cadastro[int(sel[0])] if sel else None

    def novo_cadastro(self):
        self.janela_cadastro("Novo item")

    def editar_cadastro(self):
        antigo = self.item_cadastro()
        if antigo:
            self.janela_cadastro("Editar item", antigo.codigo, antigo.nome, texto_preco(antigo.preco))

    def janela_cadastro(self, titulo, codigo="", nome="", preco=""):
        def confirmar(*textos):
            item = validar_item(*textos)
            gravar_item(ITENS, item, codigo or None)
            return item

        def depois(item):
            self.recarregar(avisar=False)
            self.selecionar_cadastro(item.codigo)
        JanelaItem(self, titulo, "Salvar item", (("codigo", "Código", codigo), ("nome", "Nome", nome),
                                                 ("preco", "Preço (R$)", preco)), confirmar, depois)

    def excluir_cadastro(self):
        item = self.item_cadastro()
        if not item or not messagebox.askyesno(
                TITULO, f"Excluir o item {item.codigo} ({item.nome}) do cadastro?\n\n"
                        "Os orçamentos que já usam este item não mudam.", icon="warning", parent=self.root):
            return
        try:
            excluir_item(ITENS, item.codigo)
        except OSError as e:
            return self.erro(f"Não foi possível excluir o item:\n{e}")
        self.recarregar(avisar=False)

    # orçamento na tela

    def adicionar(self):
        sel = self.lista.selection()
        if not sel:
            return self.erro_busca.config(text="Escolha um item da lista." if self.filtrados
                                          else "Nenhum item encontrado.")
        item = self.filtrados[int(sel[0])]
        for n, (existente, _, _) in enumerate(self.linhas):
            if existente.codigo == item.codigo:
                marcar(self.tabela, str(n))
                self.carregar_linha()
                self.erro_busca.config(text="Este item já está no orçamento.")
                return focar(self.campo_qtd)
        self.incluir(item)

    def incluir(self, item):
        self.linhas.append([item, Decimal(1), Decimal(0)])
        self.redesenhar(selecionar=len(self.linhas) - 1)
        focar(self.campo_qtd)

    def novo_avulso(self):
        JanelaItem(self, "Item avulso (só neste orçamento)", "Adicionar",
                   (("nome", "Nome", ""), ("preco", "Preço (R$)", "")), validar_avulso, self.incluir)

    def selecionada(self):
        sel = self.tabela.selection()
        return int(sel[0]) if sel else None

    def carregar_linha(self):
        """Mostra nos campos a linha selecionada."""
        i = self.selecionada()
        if i is not None and i == self.carregada:
            return
        self.carregada = None  # os traces dos campos não aplicam nada enquanto os campos são preenchidos
        self.habilitar([*self.campos_linha, self.botao_remover], i is not None)
        self.preco.set("" if i is None else texto_preco(self.linhas[i][0].preco))
        self.qtd.set("" if i is None else formatar_numero(self.linhas[i][1]))
        self.desc.set("" if i is None else formatar_numero(self.linhas[i][2]))
        self.carregada = i
        self.aplicar_linha()

    def aplicar_linha(self):
        """Aplica na linha o que está digitado em Preço, Qtd e Desc. True se for válido."""
        i = self.carregada
        if i is None:
            self.aviso_linha.config(style="Suave.TLabel", text="Selecione um item para alterar ou remover."
                                    if self.linhas else "Adicione itens da lista ao lado.")
            return True
        try:
            item = replace(self.linhas[i][0], preco=ler_preco(self.preco.get()))
            qtd, desc = ler_decimal(self.qtd.get()), ler_decimal(self.desc.get().strip() or "0")
            subtotal_linha(item.preco, qtd, desc)  # valida as faixas
        except ValueError as e:
            texto = str(e) if not str(e).startswith("número inválido") else "digite apenas números"
            self.aviso_linha.config(style="Erro.TLabel", text=texto[0].upper() + texto[1:].rstrip(".") + ".")
            self.campo_com_erro = self.campo_preco if isinstance(e, ErroCampo) else self.campo_qtd
            return False
        self.aviso_linha.config(style="Negrito.TLabel", text=item.nome)
        self.linhas[i] = [item, qtd, desc]
        self.tabela.item(str(i), values=self.valores_linha(self.linhas[i]))
        self.atualizar_totais()
        return True

    def remover(self):
        i = self.selecionada()
        if i is None:
            return
        del self.linhas[i]
        self.redesenhar(selecionar=min(i, len(self.linhas) - 1) if self.linhas else None)

    @staticmethod
    def valores_linha(linha):
        item, qtd, desc = linha
        return (item.nome, formatar_numero(qtd), formatar_brl(item.preco), formatar_numero(desc) + "%",
                formatar_brl(subtotal_linha(item.preco, qtd, desc)))

    def redesenhar(self, selecionar=None):
        self.carregada = None
        self.erro_busca.config(text="")
        self.tabela.delete(*self.tabela.get_children())
        for n, linha in enumerate(self.linhas):
            self.tabela.insert("", "end", iid=str(n), values=self.valores_linha(linha))
        if selecionar is not None:
            marcar(self.tabela, str(selecionar))
        self.carregar_linha()
        self.atualizar_totais()

    def ao_mudar_cliente(self):
        self.erro_cliente.config(text="")
        self.atualizar_situacao()

    def desconto_geral(self):
        return ler_decimal(self.desc_geral.get().strip() or "0")

    def atualizar_totais(self):
        """Recalcula o rodapé. True se o desconto geral for válido."""
        self.atualizar_situacao()
        try:
            sub, desc, total = totais([(i.preco, q, d) for i, q, d in self.linhas], self.desconto_geral())
        except ValueError:
            self.erro_desc_geral.config(text="Use de 0 a 100")
            for rotulo in (*self.valores, self.total):
                rotulo.config(text="—")
            return False
        self.erro_desc_geral.config(text="")
        self.valores[0].config(text=formatar_brl(sub))
        self.valores[1].config(text=f"- {formatar_brl(desc)}")
        self.total.config(text=formatar_brl(total))
        return True

    # salvar, abrir e gerar PDF

    def estado(self):
        return self.cliente.get().strip(), self.desc_geral.get().strip(), tuple(map(tuple, self.linhas))

    def alterado(self):
        return bool(self.linhas) and self.estado() != self.salvo

    def atualizar_situacao(self):
        self.situacao.config(text="Total · alterações não salvas" if self.alterado()
                             else "Total · salvo" if self.linhas else "Total")

    def pode_descartar(self):
        """Pergunta se deve salvar o que está na tela. False se o usuário cancelar ou se não der para salvar."""
        if not self.alterado():
            return True
        resposta = messagebox.askyesnocancel(TITULO, "O orçamento na tela tem alterações não salvas.\n\n"
                                                     "Salvar antes de continuar?", parent=self.root)
        return self.salvar() if resposta else resposta is False

    def validar(self):
        """Confere a tela e mostra os erros junto aos campos. True se puder salvar."""
        problemas = []
        if not self.cliente.get().strip():
            self.erro_cliente.config(text="Preencha o nome do cliente.")
            problemas.append(self.campo_cliente)
        if not self.linhas:
            self.erro_busca.config(text="Adicione pelo menos um item.")
            problemas.append(self.campo_busca)
        if not self.aplicar_linha():
            problemas.append(self.campo_com_erro)
        if not self.atualizar_totais():
            problemas.append(self.campo_desc_geral)
        if problemas:
            self.abas.select(0)
            focar(problemas[0])
        return not problemas

    def salvar(self):
        if not self.validar():
            return False
        try:
            self.caminho = salvos.salvar(SALVOS, self.cliente.get().strip(), self.linhas, self.desconto_geral(),
                                         self.caminho)
        except OSError as e:
            self.erro(f"Não foi possível salvar o orçamento:\n{e}")
            return False
        self.salvo = self.estado()
        self.atualizar_situacao()
        self.listar_salvos()
        return True

    def gerar(self):
        usuario = self.usuario.get().strip()
        valido = self.validar()
        if not usuario:
            self.erro_usuario.config(text="Preencha seu nome / empresa.")
            return focar(self.campo_usuario)
        if not valido:
            return
        self.salvar()  # se falhar, já avisou; o PDF sai mesmo assim
        try:
            salvar_usuario(usuario)
            caminho = gerar_pdf(ORCAMENTOS, usuario, self.cliente.get().strip(), self.linhas, self.desconto_geral())
        except OSError as e:
            return self.erro(f"Não foi possível salvar o PDF:\n{e}")
        try:
            os.startfile(caminho)
        except OSError as e:
            self.erro(f"O PDF foi salvo, mas não foi possível abri-lo:\n{caminho}\n\n{e}")

    def mostrar(self, cliente="", desconto_geral=Decimal(0), linhas=(), caminho=None):
        """Troca o orçamento da tela. Com caminho, ele conta como salvo."""
        self.linhas = list(linhas)
        self.caminho = caminho
        self.cliente.set(cliente)
        self.desc_geral.set(formatar_numero(desconto_geral))
        self.busca.set("")
        self.salvo = self.estado() if caminho else None
        self.redesenhar()
        self.abas.select(0)
        focar(self.campo_busca if cliente else self.campo_cliente)

    def novo(self):
        if self.pode_descartar():
            self.mostrar()

    def fechar(self):
        if self.pode_descartar():
            self.root.destroy()

    def listar_salvos(self):
        self.salvos, self.ilegiveis = salvos.listar(SALVOS)
        self.filtrar_salvos()

    def filtrar_salvos(self):
        termo = self.busca_salvos.get().strip().lower()
        self.salvos_visiveis = [o for o in self.salvos if termo in o.cliente.lower()]
        self.tabela_salvos.delete(*self.tabela_salvos.get_children())
        for n, o in enumerate(self.salvos_visiveis):
            self.tabela_salvos.insert("", "end", iid=str(n), values=(
                o.cliente, f"{o.alterado_em:%d/%m/%Y %H:%M}", len(o.linhas), formatar_brl(o.total)))
        self.habilitar(self.botoes_salvos, False)
        if self.ilegiveis:
            self.aviso_salvos.config(style="Erro.TLabel", text="Não foi possível ler (os arquivos foram mantidos): "
                                     + ", ".join(self.ilegiveis[:3]) + ("…" if len(self.ilegiveis) > 3 else ""))
        else:
            self.aviso_salvos.config(style="Suave.TLabel", text="" if self.salvos_visiveis
                                     else "Nenhum orçamento deste cliente." if self.salvos
                                     else "Nenhum orçamento salvo ainda. Monte um na aba Orçamento e clique em Salvar.")

    def salvo_selecionado(self):
        sel = self.tabela_salvos.selection()
        return self.salvos_visiveis[int(sel[0])] if sel else None

    def abrir_salvo(self, duplicar=False):
        escolhido = self.salvo_selecionado()
        if not escolhido or not self.pode_descartar():
            return
        try:
            o = salvos.abrir(escolhido.caminho)  # relê: pode ter sido salvo agora
        except (OSError, ValueError) as e:
            self.listar_salvos()
            return self.erro(f"Não foi possível abrir o orçamento:\n{e}")
        if duplicar:
            self.mostrar("", o.desconto_geral, self.precos_do_cadastro(o.linhas))
        else:
            self.mostrar(o.cliente, o.desconto_geral, o.linhas, o.caminho)

    def precos_do_cadastro(self, linhas):
        """Linhas da cópia, com os preços do cadastro se algum for diferente e o usuário quiser."""
        def atual(item):
            return self.itens.get(item.codigo, item).preco

        mudaram = list(dict.fromkeys(i for i, _, _ in linhas if atual(i) != i.preco))
        if not mudaram:
            return linhas
        lista = "\n".join(f"{i.nome}: {formatar_brl(i.preco)} → {formatar_brl(atual(i))}" for i in mudaram[:15])
        extra = f"\n... e mais {len(mudaram) - 15}" if len(mudaram) > 15 else ""
        if not messagebox.askyesno(TITULO, f"O preço destes itens é diferente no cadastro:\n\n{lista}{extra}\n\n"
                                           "Usar os preços do cadastro na cópia?", parent=self.root):
            return linhas
        return [[replace(i, preco=atual(i)), q, d] for i, q, d in linhas]

    def abrir_pasta(self):
        try:
            ORCAMENTOS.mkdir(parents=True, exist_ok=True)
            os.startfile(ORCAMENTOS)
        except OSError as e:
            self.erro(f"Não foi possível abrir a pasta dos PDFs:\n{ORCAMENTOS}\n\n{e}")

    def excluir_salvo(self):
        o = self.salvo_selecionado()
        if not o or not messagebox.askyesno(
                TITULO, f"Excluir o orçamento de {o.cliente} ({formatar_brl(o.total)})?\n\n"
                        "Os PDFs já gerados não são apagados.", icon="warning", parent=self.root):
            return
        try:
            o.caminho.unlink(missing_ok=True)
        except OSError as e:
            return self.erro(f"Não foi possível excluir o orçamento:\n{e}")
        if o.caminho == self.caminho:  # continua na tela, como não salvo
            self.caminho = self.salvo = None
            self.atualizar_situacao()
        self.listar_salvos()


def main():
    try:  # texto nítido em telas com escala (125%, 150%)
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    root.title(f"{TITULO} {VERSAO}")
    root.iconbitmap(default=str(ICONE))
    px = App(root).px
    largura, altura = root.winfo_screenwidth(), root.winfo_screenheight()
    root.minsize(min(px(900), largura), min(px(560), altura - px(80)))
    root.geometry(f"{min(px(1080), largura)}x{min(px(680), altura - px(80))}")
    root.mainloop()


if __name__ == "__main__":
    main()
