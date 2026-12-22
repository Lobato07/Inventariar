"""Leitura do itens.txt e cálculos do orçamento (sem GUI)."""
import os
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

EXEMPLO = "# codigo;nome;preco\nP001;Parafuso 5mm;0,50\nS001;Mão de obra (hora);80,00\n"
CENTAVO = Decimal("0.01")


@dataclass(frozen=True)
class Item:
    codigo: str
    nome: str
    preco: Decimal


class ErroCampo(ValueError):
    """Valor inválido num campo do cadastro: 'codigo', 'nome' ou 'preco'."""

    def __init__(self, campo, mensagem):
        super().__init__(mensagem)
        self.campo = campo


def ler_decimal(texto):
    """Converte '1,5' ou '1.5' em Decimal. ValueError se inválido."""
    try:
        valor = Decimal(texto.strip().replace(",", "."))
    except InvalidOperation:
        raise ValueError(f"número inválido: {texto!r}") from None
    if not valor.is_finite():
        raise ValueError(f"número inválido: {texto!r}")
    return valor


def gravar_arquivo(caminho, texto):
    """Grava num temporário e troca no final: uma queda no meio não corrompe o arquivo que existia."""
    temporario = Path(f"{caminho}.tmp")
    temporario.write_text(texto, encoding="utf-8")
    os.replace(temporario, caminho)


def _ler_linhas(caminho):
    """Linhas do itens.txt. Cria o arquivo de exemplo se não existir."""
    caminho = Path(caminho)
    if not caminho.exists():
        caminho.write_text(EXEMPLO, encoding="utf-8")
    try:
        texto = caminho.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:  # arquivo salvo em ANSI por editor antigo
        texto = caminho.read_text(encoding="cp1252")
    return texto.splitlines()


def _ler_item(linha):
    """Item da linha; None se vazia ou comentário; ValueError se inválida."""
    linha = linha.strip()
    if not linha or linha.startswith("#"):
        return None
    partes = [p.strip() for p in linha.split(";")]
    if len(partes) != 3 or not partes[0] or not partes[1]:
        raise ValueError("use o formato codigo;nome;preco")
    preco = ler_decimal(partes[2])
    if preco < 0:
        raise ValueError("preço negativo")
    return Item(partes[0], partes[1], preco)


def carregar_itens(caminho):
    """Lê o itens.txt. Retorna (itens por código, avisos). Cria o arquivo de exemplo se não existir."""
    itens, avisos = {}, []
    for n, linha in enumerate(_ler_linhas(caminho), start=1):
        try:
            item = _ler_item(linha)
        except ValueError as e:
            avisos.append(f"Linha {n} ignorada ({e}): {linha.strip()}")
            continue
        if item is None:
            continue
        if item.codigo in itens:
            avisos.append(f"Linha {n} ignorada (código {item.codigo} repetido): {linha.strip()}")
            continue
        itens[item.codigo] = item
    return itens, avisos


def ler_preco(texto):
    """Preço digitado pelo usuário. ErroCampo se inválido."""
    texto = texto.strip()
    if not texto:
        raise ErroCampo("preco", "Preencha o preço.")
    try:
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", texto):  # "1.500" seria lido como 1,50
            raise ValueError
        valor = ler_decimal(texto)
        arredondar(valor)
    except ValueError:
        raise ErroCampo("preco", "Preço inválido. Use só vírgula nos centavos (ex.: 1500,00).") from None
    if valor < 0:
        raise ErroCampo("preco", "O preço não pode ser negativo.")
    return valor


def texto_preco(valor):
    """Preço como se digita: Decimal('0.50') -> '0,50'."""
    return format(valor, "f").replace(".", ",")


def validar_item(codigo, nome, preco):
    """Item a partir dos textos digitados no cadastro. ErroCampo se algum for inválido."""
    codigo, nome = (" ".join(t.split()) for t in (codigo, nome))
    for campo, rotulo, texto in (("codigo", "o código", codigo), ("nome", "o nome", nome)):
        if not texto:
            raise ErroCampo(campo, f"Preencha {rotulo}.")
        if ";" in texto:
            raise ErroCampo(campo, "Não use ponto e vírgula (;).")
    if codigo.startswith("#"):
        raise ErroCampo("codigo", "O código não pode começar com #.")
    return Item(codigo, nome, ler_preco(preco))


def validar_avulso(nome, preco):
    """Item só do orçamento: sem código e fora do itens.txt. ErroCampo se algum texto for inválido."""
    nome = " ".join(nome.split())
    if not nome:
        raise ErroCampo("nome", "Preencha o nome.")
    return Item("", nome, ler_preco(preco))


def _codigos(linhas):
    """Código de cada linha (None se não for um item válido)."""
    codigos = []
    for linha in linhas:
        try:
            item = _ler_item(linha)
        except ValueError:
            item = None
        codigos.append(item and item.codigo)
    return codigos


def gravar_item(caminho, item, codigo_antigo=None):
    """Inclui o item ou, com codigo_antigo, altera a linha dele. O resto do arquivo fica igual."""
    linhas = _ler_linhas(caminho)
    codigos = _codigos(linhas)
    if item.codigo != codigo_antigo and item.codigo in codigos:
        raise ErroCampo("codigo", f"O código {item.codigo} já está em uso.")
    nova = f"{item.codigo};{item.nome};{texto_preco(item.preco)}"
    if codigo_antigo is None:
        linhas.append(nova)
    elif codigo_antigo in codigos:
        linhas[codigos.index(codigo_antigo)] = nova
    else:
        raise ValueError(f"O item {codigo_antigo} não está mais no itens.txt.")
    gravar_arquivo(caminho, "\n".join(linhas) + "\n")


def excluir_item(caminho, codigo):
    """Remove todas as linhas do código, senão uma repetida passaria a valer."""
    linhas = _ler_linhas(caminho)
    restantes = [l for l, c in zip(linhas, _codigos(linhas)) if c != codigo]
    gravar_arquivo(caminho, "".join(l + "\n" for l in restantes))


def buscar(itens, termo):
    """Itens cujo código ou nome contém o termo (sem diferenciar maiúsculas)."""
    t = termo.strip().lower()
    return [i for i in itens.values() if t in i.codigo.lower() or t in i.nome.lower()]


def arredondar(valor):
    try:
        return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)
    except InvalidOperation:  # mais dígitos do que o Decimal guarda
        raise ValueError("valor grande demais") from None


def _validar_desconto(desconto):
    if not 0 <= desconto <= 100:
        raise ValueError("desconto deve estar entre 0 e 100")


def subtotal_linha(preco, qtd, desconto=Decimal(0)):
    """preço × qtd com desconto % do item, arredondado como aparece no PDF."""
    if qtd <= 0:
        raise ValueError("quantidade deve ser maior que zero")
    _validar_desconto(desconto)
    return arredondar(preco * qtd * (1 - desconto / 100))


def totais(linhas, desconto_geral=Decimal(0)):
    """linhas: (preco, qtd, desconto). Retorna (subtotal, valor do desconto geral, total).

    Soma os subtotais já arredondados de cada linha, para o PDF fechar a conta.
    """
    _validar_desconto(desconto_geral)
    subtotal = sum((subtotal_linha(*l) for l in linhas), Decimal(0))
    desconto = arredondar(subtotal * desconto_geral / 100)
    return subtotal, desconto, subtotal - desconto


def formatar_brl(valor):
    """Decimal('1234.5') -> 'R$ 1.234,50'."""
    s = f"{arredondar(valor):,.2f}"
    return "R$ " + s.replace(",", "_").replace(".", ",").replace("_", ".")


def formatar_numero(valor):
    """Decimal('1.50') -> '1,5'; Decimal('10') -> '10'."""
    return format(valor.normalize(), "f").replace(".", ",")
