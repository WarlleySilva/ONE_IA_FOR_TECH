"""Roda o pipeline de extracao/limpeza/chunking (Card 2) sobre todo o corpus em docs/
e imprime um resumo, para validar a qualidade da extracao antes de indexar (Card 3).

Uso:
    python scripts/process_corpus.py
    python scripts/process_corpus.py --output /caminho/para/chunks.json
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "services" / "document-parser"))

from app.pipeline import FormatoNaoSuportado, formatos_suportados, processar_arquivo  # noqa: E402

DOCS = ROOT / "docs"

# arquivos de metadado do proprio catalogo (Card 1), nao sao documentos de negocio
ARQUIVOS_IGNORADOS = {"CATALOGO.md", "catalogo.csv"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", help="Caminho para salvar todos os chunks em JSON")
    parser.add_argument("--preview-chars", type=int, default=160)
    args = parser.parse_args()

    extensoes_suportadas = set(formatos_suportados())
    todos_os_chunks = []
    resumo = []

    for caminho in sorted(DOCS.rglob("*")):
        if caminho.is_dir() or caminho.suffix.lower() not in extensoes_suportadas:
            continue
        if caminho.name in ARQUIVOS_IGNORADOS:
            continue

        caminho_relativo = str(caminho.relative_to(DOCS)).replace("\\", "/")
        try:
            resultado = processar_arquivo(str(caminho), caminho_relativo)
        except FormatoNaoSuportado as exc:
            print(f"[SKIP] {caminho_relativo}: {exc}")
            continue

        resumo.append((caminho_relativo, resultado.total_chunks))
        print(f"\n=== {caminho_relativo} ({resultado.total_chunks} chunks) ===")
        if resultado.chunks:
            primeiro = resultado.chunks[0]
            preview = primeiro.texto[: args.preview_chars].replace("\n", " ")
            print(f"  [{primeiro.metadata.localizacao}] {preview}...")
            print(f"  categoria={primeiro.metadata.categoria} | area={primeiro.metadata.area_responsavel}")

        todos_os_chunks.extend(c.model_dump() for c in resultado.chunks)

    print("\n--- Resumo geral ---")
    for nome, n in resumo:
        print(f"  {nome}: {n} chunks")
    print(f"\nArquivos processados: {len(resumo)}")
    print(f"Total de chunks gerados: {len(todos_os_chunks)}")

    if args.output:
        Path(args.output).write_text(json.dumps(todos_os_chunks, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nChunks salvos em: {args.output}")


if __name__ == "__main__":
    main()
