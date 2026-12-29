"""Verifica e baixa atualizações pelas Releases do GitHub (sem GUI)."""
import json
import ssl
import tempfile
import urllib.request
from pathlib import Path

import truststore

REPO = "Lobato07/Inventariar"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
DOWNLOAD = f"https://github.com/{REPO}/releases/download/"
PAGINA = f"https://github.com/{REPO}/releases/latest"  # para baixar pelo navegador
INSTALADOR = "Inventariar-Setup.exe"


def versao_tupla(versao):
    """'v1.10.0' -> (1, 10, 0), para comparar números e não texto."""
    return tuple(int(p) for p in versao.strip().lstrip("vV").split("."))


def conectar(url, timeout, **cabecalhos):
    """Abre a url conferindo o certificado pelo Windows, que busca o que faltar no computador.

    O padrão do Python só aceita os já instalados, e em alguns computadores falta o que o GitHub usa.
    """
    req = urllib.request.Request(url, headers={"User-Agent": "Inventariar", **cabecalhos})
    return urllib.request.urlopen(req, timeout=timeout, context=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT))


def ultima_release(timeout=15):
    """(tag, url do instalador ou None) da última Release publicada."""
    with conectar(API, timeout, Accept="application/vnd.github+json") as resp:
        dados = json.load(resp)
    url = next((a["browser_download_url"] for a in dados.get("assets", []) if a["name"] == INSTALADOR), None)
    return dados["tag_name"], url


def verificar(atual, consultar=ultima_release):
    """(versão nova, url) se houver atualização; senão None. Levanta erro se não conseguir verificar."""
    tag, url = consultar()
    # só aceita instalador publicado no próprio repositório
    if url and url.startswith(DOWNLOAD) and versao_tupla(tag) > versao_tupla(atual):
        return tag.lstrip("vV"), url
    return None


def baixar(url, timeout=60):
    """Baixa o instalador para uma pasta temporária e retorna o caminho."""
    destino = Path(tempfile.mkdtemp(prefix="inventariar_")) / INSTALADOR
    with conectar(url, timeout) as resp, open(destino, "wb") as arq:
        while bloco := resp.read(1 << 16):
            arq.write(bloco)
    return destino
