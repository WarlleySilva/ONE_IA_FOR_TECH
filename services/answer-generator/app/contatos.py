import csv
import logging
import os
from functools import lru_cache
from pathlib import Path

logger = logging.getLogger(__name__)


def _resolver_contatos_padrao() -> Path:
    """Mesma logica de resolucao de caminho do catalogo (Card 1/2): em checkout local
    o CSV fica em <repo>/docs/contatos_areas.csv, no container cai para /docs (caminho
    de montagem padrao deste servico)."""
    caminhos = Path(__file__).resolve().parents
    if len(caminhos) > 3:
        candidato = caminhos[3] / "docs" / "contatos_areas.csv"
        if candidato.exists():
            return candidato
    return Path("/docs/contatos_areas.csv")


CONTATOS_CSV_PATH = Path(os.environ.get("CONTATOS_CSV_PATH", str(_resolver_contatos_padrao())))


@lru_cache(maxsize=1)
def _carregar() -> dict[str, str]:
    if not CONTATOS_CSV_PATH.exists():
        logger.warning("Lista de contatos das areas nao encontrada em %s.", CONTATOS_CSV_PATH)
        return {}
    with open(CONTATOS_CSV_PATH, encoding="utf-8") as f:
        return {linha["area_responsavel"]: linha["email"] for linha in csv.DictReader(f)}


def buscar(area_responsavel: str) -> str | None:
    return _carregar().get(area_responsavel)
