"""Cadastro de clientes: um arquivo JSON por cliente (sem GUI)."""
import json
import re
import unicodedata
from dataclasses import dataclass, replace
from datetime import date, datetime
from pathlib import Path
from uuid import uuid4

from orcamento import ErroCampo, gravar_arquivo

TEXTOS = ("nome", "telefone", "cpf", "rg", "cep", "endereco")


@dataclass(frozen=True)
class Cliente:
    nome: str
    telefone: str = ""
    nascimento: date | None = None
    cpf: str = ""
    rg: str = ""
    cep: str = ""
    endereco: str = ""
    subclientes: tuple = ()
    id: str = ""  # nome do arquivo, sem .json; é o que liga o orçamento ao cliente

    def faz_aniversario(self, hoje=None):
        """True se o aniversário é no mês de hoje."""
        return bool(self.nascimento) and self.nascimento.month == (hoje or date.today()).month


def chave(texto):
    """Texto para comparar nomes: sem maiúsculas, acentos nem espaços sobrando."""
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", texto) if not unicodedata.combining(c))
    return " ".join(sem_acento.casefold().split())


def _so_numeros(campo, rotulo, texto, quantos):
    numeros = re.sub(r"[\s./-]", "", texto)
    if numeros and not re.fullmatch(rf"[0-9]{{{quantos}}}", numeros):
        raise ErroCampo(campo, f"{rotulo} tem {quantos} números.")
    return numeros


def _ler_nascimento(texto):
    if not texto:
        return None
    try:
        data = datetime.strptime(re.sub(r"^(\d\d)(\d\d)(\d{4})$", r"\1/\2/\3", texto), "%d/%m/%Y").date()
    except ValueError:
        raise ErroCampo("nascimento", "Use dia/mês/ano: 12/12/1980.") from None
    if not date(1900, 1, 1) <= data <= date.today():
        raise ErroCampo("nascimento", "Confira o ano.")
    return data


def validar_cliente(nome, telefone, nascimento, cpf, rg, cep, endereco, subclientes, id=""):
    """Cliente a partir dos textos digitados. ErroCampo se algum for inválido. Só o nome é obrigatório."""
    nome, telefone, nascimento, rg, endereco = (
        " ".join(t.split()) for t in (nome, telefone, nascimento, rg, endereco))
    if not nome:
        raise ErroCampo("nome", "Preencha o nome.")
    cpf, cep = _so_numeros("cpf", "O CPF", cpf, 11), _so_numeros("cep", "O CEP", cep, 8)
    subs = {}
    for s in re.split("[,;]", subclientes):
        if s.strip():
            subs.setdefault(chave(s), " ".join(s.split()))
    return Cliente(nome, telefone, _ler_nascimento(nascimento), cpf and f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}",
                   rg, cep and f"{cep[:5]}-{cep[5:]}", endereco, tuple(subs.values()), id)


def salvar(pasta, cliente):
    """Grava o cliente (sem id: novo). Retorna o Cliente com id. ErroCampo se o nome já for de outro."""
    if any(chave(c.nome) == chave(cliente.nome) and c.id != cliente.id for c in listar(pasta)[0].values()):
        raise ErroCampo("nome", "Já existe um cliente com este nome.")
    cliente = replace(cliente, id=cliente.id or uuid4().hex)
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    dados = {campo: getattr(cliente, campo) for campo in TEXTOS}
    dados["nascimento"] = cliente.nascimento and cliente.nascimento.isoformat()
    dados["subclientes"] = cliente.subclientes
    gravar_arquivo(pasta / f"{cliente.id}.json", json.dumps(dados, ensure_ascii=False, indent=2))
    return cliente


def excluir(pasta, id):
    (Path(pasta) / f"{id}.json").unlink(missing_ok=True)


def _abrir(caminho):
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        textos = {campo: str(dados[campo]) for campo in TEXTOS}
        if not textos["nome"].strip():
            raise ValueError("sem nome")
        return Cliente(**textos, nascimento=dados["nascimento"] and date.fromisoformat(dados["nascimento"]),
                       subclientes=tuple(map(str, dados["subclientes"])), id=caminho.stem)
    except (KeyError, TypeError) as e:
        raise ValueError(f"arquivo inválido: {e}") from None


def listar(pasta):
    """({id: Cliente} em ordem alfabética, nomes dos arquivos que não puderam ser lidos)."""
    lidos, ilegiveis = [], []
    for caminho in sorted(Path(pasta).glob("*.json")):
        try:
            lidos.append(_abrir(caminho))
        except (OSError, ValueError):
            ilegiveis.append(caminho.name)
    return {c.id: c for c in sorted(lidos, key=lambda c: chave(c.nome))}, ilegiveis
