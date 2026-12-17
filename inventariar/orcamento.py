"""Leitura do itens.txt e cálculos do orçamento (sem GUI)."""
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


def ler_decimal(texto):
    """Converte '1,5' ou '1.5' em Decimal. ValueError se inválido."""
    try:
        valor = Decimal(texto.strip().replace(",", "."))
    except InvalidOperation:
        raise ValueError(f"número inválido: {texto!r}") from None
    if not valor.is_finite():
        raise ValueError(f"número inválido: {texto!r}")
    return valor


def carregar_itens(caminho):
    """Lê o itens.txt. Retorna (itens por código, avisos). Cria o arquivo de exemplo se não existir."""
    caminho = Path(caminho)
    if not caminho.exists():
        caminho.write_text(EXEMPLO, encoding="utf-8")
    try:
        texto = caminho.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:  # arquivo salvo em ANSI por editor antigo
        texto = caminho.read_text(encoding="cp1252")

    itens, avisos = {}, []
    for n, linha in enumerate(texto.splitlines(), start=1):
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        partes = [p.strip() for p in linha.split(";")]
        try:
            if len(partes) != 3 or not partes[0] or not partes[1]:
                raise ValueError("use o formato codigo;nome;preco")
            preco = ler_decimal(partes[2])
            if preco < 0:
                raise ValueError("preço negativo")
        except ValueError as e:
            avisos.append(f"Linha {n} ignorada ({e}): {linha}")
            continue
        codigo = partes[0]
        if codigo in itens:
            avisos.append(f"Linha {n} ignorada (código {codigo} repetido): {linha}")
            continue
        itens[codigo] = Item(codigo, partes[1], preco)
    return itens, avisos


def buscar(itens, termo):
    """Itens cujo código ou nome contém o termo (sem diferenciar maiúsculas)."""
    t = termo.strip().lower()
    return [i for i in itens.values() if t in i.codigo.lower() or t in i.nome.lower()]


def arredondar(valor):
    return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)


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
