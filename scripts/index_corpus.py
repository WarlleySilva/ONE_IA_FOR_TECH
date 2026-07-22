"""Indexa todo o corpus em docs/ no vector store (Card 3): para cada arquivo, chama o
document-parser (Card 2) para extrair/limpar/dividir em chunks, gera o embedding de
cada chunk via o adaptador da OCI Generative AI, e grava tudo no Postgres/pgvector
com os metadados de negocio.

Pensado pra rodar de dentro da rede docker onde os servicos estao (wslabs_shared),
ja que fala com os outros containers pelo nome (document-parser, oci-genai-adapter,
rag-postgres). Ver README para o comando completo de execucao.

Uso:
    python scripts/index_corpus.py
    python scripts/index_corpus.py --somente financeiro/dre_2025.csv
"""
import argparse
import os
from pathlib import Path

import psycopg2
import requests

DOCUMENT_PARSER_URL = os.environ.get("DOCUMENT_PARSER_URL", "http://document-parser:8000")
OCI_ADAPTER_URL = os.environ.get("OCI_ADAPTER_URL", "http://oci-genai-adapter:8010")
PG_DSN = os.environ["PG_DSN"]  # ex: "host=rag-postgres dbname=agente_rag user=agente password=..."

DOCS_DIR = Path(os.environ.get("DOCS_DIR", "/docs"))
FORMATOS_SUPORTADOS = {".pdf", ".docx", ".xlsx", ".pptx", ".md", ".csv", ".json", ".html", ".htm"}
ARQUIVOS_IGNORADOS = {"CATALOGO.md", "catalogo.csv", "contatos_areas.csv"}


def extrair_chunks(caminho_absoluto: Path, caminho_relativo: str) -> list[dict]:
    with open(caminho_absoluto, "rb") as f:
        resp = requests.post(
            f"{DOCUMENT_PARSER_URL}/extract",
            files={"file": (caminho_absoluto.name, f)},
            data={"caminho_relativo": caminho_relativo},
        )
    resp.raise_for_status()
    return resp.json()["chunks"]


def gerar_embedding(texto: str) -> list[float]:
    resp = requests.post(f"{OCI_ADAPTER_URL}/v1/embeddings", json={"input": texto, "input_type": "SEARCH_DOCUMENT"})
    resp.raise_for_status()
    return resp.json()["data"][0]["embedding"]


def gravar_chunk(cur, chunk: dict, vetor: list[float]) -> None:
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


def remover_chunks_existentes(cur, caminho_relativo: str) -> None:
    """Reindexacao e feita como 'apagar e reinserir' por arquivo, nao upsert por
    chunk_id: como o id de um chunk depende so de (arquivo, posicao), uma mudanca na
    estrutura do documento (ex: nova secao no meio) desalinharia metadados antigos
    de linhas que sobrariam com o texto novo em posicoes deslocadas."""
    cur.execute("DELETE FROM document_chunks WHERE arquivo = %s", (caminho_relativo,))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--somente", help="Indexa apenas um arquivo (caminho relativo a docs/)")
    args = parser.parse_args()

    conn = psycopg2.connect(PG_DSN)
    cur = conn.cursor()
    total_chunks = 0
    total_arquivos = 0

    if args.somente:
        candidatos = [DOCS_DIR / args.somente]
    else:
        candidatos = sorted(DOCS_DIR.rglob("*"))

    for caminho in candidatos:
        if caminho.is_dir() or caminho.suffix.lower() not in FORMATOS_SUPORTADOS:
            continue
        if caminho.name in ARQUIVOS_IGNORADOS:
            continue

        caminho_relativo = str(caminho.relative_to(DOCS_DIR)).replace("\\", "/")
        chunks = extrair_chunks(caminho, caminho_relativo)

        remover_chunks_existentes(cur, caminho_relativo)
        for chunk in chunks:
            vetor = gerar_embedding(chunk["texto"])
            gravar_chunk(cur, chunk, vetor)

        conn.commit()
        total_arquivos += 1
        total_chunks += len(chunks)
        print(f"{caminho_relativo}: {len(chunks)} chunks indexados")

    print(f"\nArquivos indexados: {total_arquivos}")
    print(f"Total de chunks no vector store: {total_chunks}")

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
