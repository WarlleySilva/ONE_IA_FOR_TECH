"""Reindexa o corpus inteiro em docs/ chamando o servico indexer (Card 6) arquivo por
arquivo - a mesma logica de extracao/embedding/gravacao usada pelo pipeline incremental
disparado pelo webhook de push do GitHub, sem duplicar codigo entre os dois.

Pensado pra rodar de dentro da rede docker onde os servicos estao (wslabs_shared), ja
que fala com o indexer pelo nome do container. Ver README para o comando completo de
execucao.

Uso:
    python scripts/index_corpus.py
    python scripts/index_corpus.py --somente financeiro/dre_2025.csv
"""
import argparse
import os
from pathlib import Path

import requests

INDEXER_URL = os.environ.get("INDEXER_URL", "http://indexer:8040")

DOCS_DIR = Path(os.environ.get("DOCS_DIR", "/docs"))
FORMATOS_SUPORTADOS = {".pdf", ".docx", ".xlsx", ".pptx", ".md", ".csv", ".json", ".html", ".htm"}
ARQUIVOS_IGNORADOS = {"CATALOGO.md", "catalogo.csv", "contatos_areas.csv"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--somente", help="Indexa apenas um arquivo (caminho relativo a docs/)")
    args = parser.parse_args()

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
        resp = requests.post(f"{INDEXER_URL}/reindex", json={"arquivo": caminho_relativo})
        resp.raise_for_status()
        n_chunks = resp.json()["chunks"]

        total_arquivos += 1
        total_chunks += n_chunks
        print(f"{caminho_relativo}: {n_chunks} chunks indexados")

    print(f"\nArquivos indexados: {total_arquivos}")
    print(f"Total de chunks no vector store: {total_chunks}")


if __name__ == "__main__":
    main()
