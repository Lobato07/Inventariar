"""Inventariar: tela para montar orçamentos e gerar PDF."""
import os
import subprocess
import sys
import threading
import tkinter as tk
from decimal import Decimal
from pathlib import Path
from tkinter import messagebox, ttk

from orcamento import buscar, carregar_itens, formatar_brl, formatar_numero, ler_decimal, subtotal_linha, totais
import atualizacao
from pdf import gerar_pdf
from versao import VERSAO

# instalado: arquivos ao lado do .exe; em desenvolvimento: ao lado deste arquivo
PASTA = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
ITENS = PASTA / "itens.txt"
CONFIG = PASTA / "config.txt"
ORCAMENTOS = PASTA / "orcamentos"
TITULO = "Inventariar"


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


class App:
    def __init__(self, root):
        self.root = root
        self.itens, self.filtrados = {}, []
        self.linhas = []  # [Item, qtd, desconto %]

        topo = ttk.Frame(root, padding=8)
        topo.pack(fill="x")
        self.usuario = tk.StringVar()
        try:
            self.usuario.set(ler_usuario())
        except OSError as e:
            self.erro(f"Não foi possível abrir {CONFIG}:\n{e}\n\n"
                      "Instale o Inventariar numa pasta onde você possa salvar arquivos (ex.: Documentos).")
        self.cliente = tk.StringVar()
        ttk.Label(topo, text="Seu nome / empresa:").pack(side="left")
        ttk.Entry(topo, textvariable=self.usuario, width=30).pack(side="left", padx=(4, 16))
        ttk.Label(topo, text="Cliente:").pack(side="left")
        ttk.Entry(topo, textvariable=self.cliente, width=30).pack(side="left", padx=4)

        meio = ttk.Frame(root, padding=(8, 0))
        meio.pack(fill="both", expand=True)

        # itens cadastrados
        esq = ttk.LabelFrame(meio, text="Itens cadastrados", padding=6)
        esq.pack(side="left", fill="y")
        self.busca = tk.StringVar()
        self.busca.trace_add("write", lambda *_: self.filtrar())
        ttk.Label(esq, text="Buscar (código ou nome):").pack(anchor="w")
        ttk.Entry(esq, textvariable=self.busca).pack(fill="x")
        self.lista = tk.Listbox(esq, width=45, height=18, exportselection=False)
        self.lista.pack(fill="y", expand=True, pady=4)
        self.lista.bind("<Double-Button-1>", lambda _: self.adicionar())
        botoes = ttk.Frame(esq)
        botoes.pack(fill="x")
        ttk.Button(botoes, text="Editar itens", command=self.editar_itens).pack(side="left")
        ttk.Button(botoes, text="Recarregar", command=self.recarregar).pack(side="left", padx=4)

        # orçamento
        dir_ = ttk.LabelFrame(meio, text="Orçamento", padding=6)
        dir_.pack(side="left", fill="both", expand=True, padx=(8, 0))
        colunas = {"codigo": ("Código", 70), "item": ("Item", 220), "qtd": ("Qtd", 50),
                   "preco": ("Preço unit.", 90), "desc": ("Desc. %", 60), "subtotal": ("Subtotal", 100)}
        self.tabela = ttk.Treeview(dir_, columns=list(colunas), show="headings", selectmode="browse")
        for col, (titulo, largura) in colunas.items():
            self.tabela.heading(col, text=titulo)
            self.tabela.column(col, width=largura, anchor="w" if col in ("codigo", "item") else "e")
        self.tabela.pack(fill="both", expand=True)
        self.tabela.bind("<<TreeviewSelect>>", lambda _: self.carregar_linha())

        campos = ttk.Frame(dir_)
        campos.pack(fill="x", pady=(6, 0))
        self.qtd, self.desc = tk.StringVar(value="1"), tk.StringVar(value="0")
        ttk.Label(campos, text="Qtd:").pack(side="left")
        ttk.Entry(campos, textvariable=self.qtd, width=8).pack(side="left", padx=(2, 8))
        ttk.Label(campos, text="Desc. %:").pack(side="left")
        ttk.Entry(campos, textvariable=self.desc, width=6).pack(side="left", padx=(2, 8))
        ttk.Button(campos, text="Adicionar", command=self.adicionar).pack(side="left")
        ttk.Button(campos, text="Salvar alteração", command=self.salvar_alteracao).pack(side="left", padx=4)
        ttk.Button(campos, text="Remover item", command=self.remover).pack(side="left")

        rodape = ttk.Frame(root, padding=8)
        rodape.pack(fill="x")
        self.desc_geral = tk.StringVar(value="0")
        self.desc_geral.trace_add("write", lambda *_: self.atualizar_totais())
        ttk.Label(rodape, text="Desconto geral %:").pack(side="left")
        ttk.Entry(rodape, textvariable=self.desc_geral, width=6).pack(side="left", padx=4)
        ttk.Button(rodape, text="Gerar PDF", command=self.gerar).pack(side="right")
        self.resumo = ttk.Label(rodape, font=("Segoe UI", 11, "bold"))
        self.resumo.pack(side="right", padx=16)

        self.recarregar()
        self.atualizar_totais()
        self.em_segundo_plano(lambda: atualizacao.verificar(VERSAO), self.oferecer_atualizacao)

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
                                           "Atualizar agora? O Inventariar será fechado e aberto de novo; "
                                           "o orçamento que estiver na tela será perdido.", parent=self.root):
            return
        self.root.config(cursor="watch")
        self.root.title(f"{TITULO} - baixando atualização...")
        self.em_segundo_plano(lambda: atualizacao.baixar(url), self.instalar_atualizacao)

    def instalar_atualizacao(self, instalador):
        self.root.config(cursor="")
        self.root.title(f"{TITULO} {VERSAO}")
        if isinstance(instalador, Exception):
            return self.erro(f"Não foi possível baixar a atualização:\n{instalador}\n\nTente de novo mais tarde.")
        subprocess.Popen([str(instalador), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS"])
        self.root.destroy()

    def erro(self, texto):
        messagebox.showerror(TITULO, texto, parent=self.root)

    def recarregar(self):
        try:
            self.itens, avisos = carregar_itens(ITENS)
        except OSError as e:
            self.itens, avisos = {}, []
            self.erro(f"Não foi possível abrir {ITENS}:\n{e}")
        self.filtrar()
        if avisos:
            extra = f"\n... e mais {len(avisos) - 15}" if len(avisos) > 15 else ""
            messagebox.showwarning(TITULO, "Problemas no itens.txt:\n\n" + "\n".join(avisos[:15]) + extra,
                                   parent=self.root)

    def editar_itens(self):
        subprocess.Popen(["notepad.exe", str(ITENS)])

    def filtrar(self):
        self.filtrados = buscar(self.itens, self.busca.get())
        self.lista.delete(0, "end")
        for i in self.filtrados:
            self.lista.insert("end", f"{i.codigo} — {i.nome} — {formatar_brl(i.preco)}")

    def ler_campos(self):
        """(qtd, desconto) validados; ValueError com mensagem para o usuário."""
        qtd = ler_decimal(self.qtd.get())
        desc = ler_decimal(self.desc.get() or "0")
        subtotal_linha(Decimal(1), qtd, desc)  # valida faixa de qtd e desconto
        return qtd, desc

    def adicionar(self):
        sel = self.lista.curselection()
        if not sel:
            return self.erro("Escolha um item na lista de itens cadastrados.")
        try:
            qtd, desc = self.ler_campos()
        except ValueError as e:
            return self.erro(str(e).capitalize())
        self.linhas.append([self.filtrados[sel[0]], qtd, desc])
        self.redesenhar()

    def selecionada(self):
        sel = self.tabela.selection()
        return int(sel[0]) if sel else None

    def carregar_linha(self):
        i = self.selecionada()
        if i is not None:
            _, qtd, desc = self.linhas[i]
            self.qtd.set(formatar_numero(qtd))
            self.desc.set(formatar_numero(desc))

    def salvar_alteracao(self):
        i = self.selecionada()
        if i is None:
            return self.erro("Selecione um item do orçamento para alterar.")
        try:
            self.linhas[i][1:] = self.ler_campos()
        except ValueError as e:
            return self.erro(str(e).capitalize())
        self.redesenhar(selecionar=i)

    def remover(self):
        i = self.selecionada()
        if i is None:
            return self.erro("Selecione um item do orçamento para remover.")
        del self.linhas[i]
        self.redesenhar()

    def redesenhar(self, selecionar=None):
        self.tabela.delete(*self.tabela.get_children())
        for n, (item, qtd, desc) in enumerate(self.linhas):
            self.tabela.insert("", "end", iid=str(n), values=(
                item.codigo, item.nome, formatar_numero(qtd),
                formatar_brl(item.preco), formatar_numero(desc) + "%",
                formatar_brl(subtotal_linha(item.preco, qtd, desc))))
        if selecionar is not None:
            self.tabela.selection_set(str(selecionar))
        self.atualizar_totais()

    def desconto_geral(self):
        return ler_decimal(self.desc_geral.get() or "0")

    def atualizar_totais(self):
        try:
            sub, desc, total = totais([(i.preco, q, d) for i, q, d in self.linhas], self.desconto_geral())
        except ValueError:
            return self.resumo.config(text="Desconto geral inválido (use 0 a 100)")
        self.resumo.config(text=f"Subtotal: {formatar_brl(sub)}   Desconto: - {formatar_brl(desc)}   "
                                f"Total: {formatar_brl(total)}")

    def gerar(self):
        usuario, cliente = self.usuario.get().strip(), self.cliente.get().strip()
        if not usuario:
            return self.erro("Preencha seu nome / empresa.")
        if not cliente:
            return self.erro("Preencha o nome do cliente.")
        if not self.linhas:
            return self.erro("Adicione pelo menos um item ao orçamento.")
        try:
            dg = self.desconto_geral()
            totais([], dg)  # valida faixa
        except ValueError:
            return self.erro("Desconto geral deve ser um número entre 0 e 100.")
        try:
            salvar_usuario(usuario)
            caminho = gerar_pdf(ORCAMENTOS, usuario, cliente, self.linhas, dg)
        except OSError as e:
            return self.erro(f"Não foi possível salvar o PDF:\n{e}")
        os.startfile(caminho)


def main():
    try:  # texto nítido em telas com escala (125%, 150%)
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    root.title(f"{TITULO} {VERSAO}")
    root.minsize(900, 500)
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
