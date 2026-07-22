import logging
from pathlib import Path

import psycopg2
import requests

from . import config

logger = logging.getLogger(__name__)


class ArquivoNaoSuportado(Exception):
    pass


class ArquivoNaoEncontrado(Exception):
    pass


def _validar_arquivo(caminho_relativo: str) -> Path:
    caminho = (config.DOCS_DIR / caminho_relativo).resolve()
    if config.DOCS_DIR.resolve() not in caminho.parents and caminho != config.DOCS_DIR.resolve():
        raise ArquivoNaoSuportado(f"Caminho fora de docs/: {caminho_relativo}")
    if caminho.name in config.ARQUIVOS_IGNORADOS or caminho.suffix.lower() not in config.FORMATOS_SUPORTADOS:
        raise ArquivoNaoSuportado(f"Formato/arquivo nao indexavel: {caminho_relativo}")
    return caminho


def _extrair_chunks(caminho_absoluto: Path, caminho_relativo: str) -> list[dict]:
    with open(caminho_absoluto, "rb") as f:
        resp = requests.post(
            f"{config.DOCUMENT_PARSER_URL}/extract",
            files={"file": (caminho_absoluto.name, f)},
            data={"caminho_relativo": caminho_relativo},
        )
    resp.raise_for_status()
    return resp.json()["chunks"]


def _gerar_embedding(texto: str) -> list[float]:
    resp = requests.post(
        f"{config.OCI_ADAPTER_URL}/v1/embeddings",
        json={"input": texto, "input_type": "SEARCH_DOCUMENT"},
    )
    resp.raise_for_status()
    return resp.json()["data"][0]["embedding"]


def _gravar_chunk(cur, chunk: dict, vetor: list[float]) -> None:
    m = chunk["metadata"]
    cur.execute(
        """
        INSERT INTO document_chunks
            (chunk_id, texto, embedding, arquivo, categoria, area_responsavel,
             formato, fonte_origem, status, ultima_atualizacao, localizacao,
             chunk_index, estrategia_chunking)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            chunk["chunk_id"], chunk["texto"], str(vetor), m["arquivo"], m["categoria"],
            m["area_responsavel"], m["formato"], m["fonte_origem"], m["status"],
            m["ultima_atualizacao"], m["localizacao"], m["chunk_index"], m["estrategia_chunking"],
        ),
    )


def reindexar_arquivo(caminho_relativo: str) -> int:
    """Reindexacao incremental de um unico arquivo (Card 6): apaga os chunks
    existentes desse arquivo e reinsere a partir do conteudo atual em docs/. E a
    mesma logica de 'apagar e reinserir' do Card 3/4, so que disparada por arquivo
    (pelo webhook do GitHub) em vez de rodar o corpus inteiro de uma vez."""
    caminho_absoluto = _validar_arquivo(caminho_relativo)
    if not caminho_absoluto.exists():
        raise ArquivoNaoEncontrado(caminho_relativo)

    chunks = _extrair_chunks(caminho_absoluto, caminho_relativo)

    with psycopg2.connect(config.PG_DSN) as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM document_chunks WHERE arquivo = %s", (caminho_relativo,))
        for chunk in chunks:
            vetor = _gerar_embedding(chunk["texto"])
            _gravar_chunk(cur, chunk, vetor)
        conn.commit()

    logger.info("Reindexado %s: %d chunks", caminho_relativo, len(chunks))
    return len(chunks)


def remover_arquivo(caminho_relativo: str) -> int:
    """Remove do vector store os chunks de um arquivo que saiu de docs/ (Card 6:
    o pipeline detecta remocao tambem, nao so criacao/edicao)."""
    with psycopg2.connect(config.PG_DSN) as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM document_chunks WHERE arquivo = %s", (caminho_relativo,))
        removidos = cur.rowcount
        conn.commit()

    logger.info("Removidos %d chunks de %s", removidos, caminho_relativo)
    return removidos
