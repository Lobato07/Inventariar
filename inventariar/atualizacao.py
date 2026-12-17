"""Verifica e baixa atualizações pelas Releases do GitHub (sem GUI)."""
import json
import tempfile
import urllib.request
from pathlib import Path

REPO = "Lobato07/Inventariar"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
DOWNLOAD = f"https://github.com/{REPO}/releases/download/"
INSTALADOR = "Inventariar-Setup.exe"


def versao_tupla(versao):
    """'v1.10.0' -> (1, 10, 0), para comparar números e não texto."""
    return tuple(int(p) for p in versao.strip().lstrip("vV").split("."))


def ultima_release(timeout=5):
    """(tag, url do instalador ou None) da última Release publicada."""
    req = urllib.request.Request(API, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "Inventariar"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        dados = json.load(resp)
    url = next((a["browser_download_url"] for a in dados.get("assets", []) if a["name"] == INSTALADOR), None)
    return dados["tag_name"], url


def verificar(atual, consultar=ultima_release):
    """(versão nova, url) se houver atualização; senão None. Nunca levanta erro."""
    try:
        tag, url = consultar()
        # só aceita instalador publicado no próprio repositório
        if url and url.startswith(DOWNLOAD) and versao_tupla(tag) > versao_tupla(atual):
            return tag.lstrip("vV"), url
    except Exception:  # sem internet, GitHub fora do ar, tag fora do padrão: segue sem atualizar
        pass
    return None


def baixar(url, timeout=60):
    """Baixa o instalador para uma pasta temporária e retorna o caminho."""
    destino = Path(tempfile.mkdtemp(prefix="inventariar_")) / INSTALADOR
    req = urllib.request.Request(url, headers={"User-Agent": "Inventariar"})
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(destino, "wb") as arq:
        while bloco := resp.read(1 << 16):
            arq.write(bloco)
    return destino
