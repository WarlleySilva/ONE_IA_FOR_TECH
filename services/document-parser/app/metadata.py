import csv
import logging
import os
from functools import lru_cache
from pathlib import Path

logger = logging.getLogger(__name__)

def _resolver_catalogo_padrao() -> Path:
    """Em checkout local o catalogo fica em <repo>/docs/catalogo.csv (3 niveis acima
    deste arquivo). Dentro do container a arvore e mais rasa, entao cai para /docs
    (caminho de montagem padrao deste servico) quando parents[3] nao existir."""
    caminhos = Path(__file__).resolve().parents
    if len(caminhos) > 3:
        candidato = caminhos[3] / "docs" / "catalogo.csv"
        if candidato.exists():
            return candidato
    return Path("/docs/catalogo.csv")


CATALOGO_CSV_PATH = Path(os.environ.get("CATALOGO_CSV_PATH", str(_resolver_catalogo_padrao())))

CAMPOS_CATALOGO = ["categoria", "area_responsavel", "formato", "fonte_origem", "status", "ultima_atualizacao"]

_VALORES_PADRAO = {
    "categoria": "Nao categorizado",
    "area_responsavel": "Nao definido",
    "formato": "desconhecido",
    "fonte_origem": "Upload manual",
    "status": "Nao curado",
    "ultima_atualizacao": "desconhecida",
}


@lru_cache(maxsize=1)
def _carregar_catalogo() -> dict[str, dict[str, str]]:
    if not CATALOGO_CSV_PATH.exists():
        logger.warning("Catalogo de metadados nao encontrado em %s; usando valores padrao.", CATALOGO_CSV_PATH)
        return {}

    catalogo: dict[str, dict[str, str]] = {}
    with open(CATALOGO_CSV_PATH, encoding="utf-8") as f:
        for linha in csv.DictReader(f):
            arquivo = linha.get("arquivo", "").strip()
            if arquivo:
                catalogo[arquivo] = {campo: linha.get(campo, "") for campo in CAMPOS_CATALOGO}
    return catalogo


def obter_metadados(caminho_relativo: str) -> dict[str, str]:
    """Busca os metadados de negocio (categoria, area responsavel, fonte, status...) de
    um documento no catalogo (docs/catalogo.csv), pela chave 'arquivo'. Se o documento
    nao estiver catalogado, devolve valores padrao explicitos em vez de falhar."""
    catalogo = _carregar_catalogo()
    caminho_normalizado = caminho_relativo.replace("\\", "/").lstrip("./")

    metadados = catalogo.get(caminho_normalizado)
    if metadados is None:
        logger.warning("Documento '%s' nao encontrado no catalogo; usando metadados padrao.", caminho_relativo)
        return dict(_VALORES_PADRAO)

    return metadados


def limpar_cache_catalogo() -> None:
    _carregar_catalogo.cache_clear()
