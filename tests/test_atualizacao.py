import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "inventariar"))
from atualizacao import DOWNLOAD, verificar, versao_tupla  # noqa: E402
from versao import VERSAO  # noqa: E402

URL = DOWNLOAD + "v1.1.0/Inventariar-Setup.exe"


def test_versao_tupla_compara_numeros():
    assert versao_tupla("v1.10.0") > versao_tupla("1.9.0")
    assert versao_tupla(VERSAO) == tuple(int(p) for p in VERSAO.split("."))


def test_verificar_encontra_versao_nova():
    assert verificar("1.0.0", lambda: ("v1.1.0", URL)) == ("1.1.0", URL)


def test_verificar_sem_atualizacao():
    assert verificar("1.1.0", lambda: ("v1.1.0", URL)) is None
    assert verificar("1.2.0", lambda: ("v1.1.0", URL)) is None


def test_verificar_ignora_release_sem_instalador_ou_de_outro_lugar():
    assert verificar("1.0.0", lambda: ("v1.1.0", None)) is None
    assert verificar("1.0.0", lambda: ("v1.1.0", "https://exemplo.com/Inventariar-Setup.exe")) is None


def test_verificar_sem_internet_ou_tag_invalida_nao_quebra():
    def sem_internet():
        raise OSError("sem rede")
    assert verificar("1.0.0", sem_internet) is None
    assert verificar("1.0.0", lambda: ("versao-nova", URL)) is None
