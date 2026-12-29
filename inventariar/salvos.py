"""Orçamentos salvos: um arquivo JSON por orçamento (sem GUI)."""
import json
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from orcamento import Item, gravar_arquivo, ler_decimal, totais

FORMATO = 1


@dataclass
class Orcamento:
    caminho: Path
    cliente: str
    alterado_em: datetime
    desconto_geral: Decimal
    linhas: list  # [Item, qtd, desconto %]
    id_cliente: str = ""  # vazio: cliente sem cadastro
    subcliente: str = ""

    @property
    def titulo(self):
        return f"{self.cliente} › {self.subcliente}" if self.subcliente else self.cliente

    @property
    def total(self):
        return totais([(i.preco, q, d) for i, q, d in self.linhas], self.desconto_geral)[2]


def salvar(pasta, cliente, linhas, desconto_geral, caminho=None, agora=None,
           id_cliente="", subcliente=""):
    """Cria um orçamento salvo ou, com caminho, atualiza o existente. Retorna o caminho."""
    agora = agora or datetime.now()
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    if caminho is None:
        base, n = f"{agora:%Y-%m-%d_%H%M%S}", 2
        caminho = pasta / f"{base}.json"
        while caminho.exists():
            caminho, n = pasta / f"{base}_{n}.json", n + 1
    dados = {
        "formato": FORMATO,
        "cliente": cliente,
        "id_cliente": id_cliente,
        "subcliente": subcliente,
        "alterado_em": agora.isoformat(timespec="seconds"),
        "desconto_geral": str(desconto_geral),
        "linhas": [{"codigo": i.codigo, "nome": i.nome, "preco": str(i.preco),
                    "qtd": str(q), "desconto": str(d)} for i, q, d in linhas],
    }
    gravar_arquivo(caminho, json.dumps(dados, ensure_ascii=False, indent=2))
    return caminho


def abrir(caminho):
    """Lê um orçamento salvo. ValueError se o arquivo não for legível."""
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
        if dados["formato"] != FORMATO:
            raise ValueError("formato desconhecido")
        o = Orcamento(
            caminho=Path(caminho),
            cliente=str(dados["cliente"]),
            alterado_em=datetime.fromisoformat(dados["alterado_em"]).replace(tzinfo=None),
            desconto_geral=ler_decimal(dados["desconto_geral"]),
            linhas=[[Item(str(l["codigo"]), str(l["nome"]), ler_decimal(l["preco"])),
                     ler_decimal(l["qtd"]), ler_decimal(l["desconto"])] for l in dados["linhas"]],
            id_cliente=str(dados.get("id_cliente", "")),  # os dois não existem em arquivos até a 1.3.0
            subcliente=str(dados.get("subcliente", "")))
        o.total  # valida as faixas de quantidade e desconto
    except (KeyError, TypeError, AttributeError) as e:
        raise ValueError(f"arquivo inválido: {e}") from None
    return o


def listar(pasta):
    """(orçamentos, do mais recente ao mais antigo; nomes dos arquivos que não puderam ser lidos)."""
    lidos, ilegiveis = [], []
    for caminho in Path(pasta).glob("*.json"):
        try:
            lidos.append(abrir(caminho))
        except (OSError, ValueError):
            ilegiveis.append(caminho.name)
    lidos.sort(key=lambda o: o.alterado_em, reverse=True)
    return lidos, ilegiveis
