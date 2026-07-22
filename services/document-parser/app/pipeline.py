import hashlib
from pathlib import Path

from .chunking import dividir_em_chunks
from .cleaning import limpar_documento
from .extractors.docx_extractor import extrair_docx
from .extractors.pdf_extractor import extrair_pdf
from .extractors.pptx_extractor import extrair_pptx
from .extractors.text_formats import extrair_csv, extrair_html, extrair_json, extrair_markdown
from .extractors.xlsx_extractor import extrair_xlsx
from .metadata import obter_metadados
from .models import Chunk, ChunkMetadata, ExtractResponse

EXTRATORES = {
    ".pdf": extrair_pdf,
    ".docx": extrair_docx,
    ".xlsx": extrair_xlsx,
    ".pptx": extrair_pptx,
    ".md": extrair_markdown,
    ".csv": extrair_csv,
    ".json": extrair_json,
    ".html": extrair_html,
    ".htm": extrair_html,
}


class FormatoNaoSuportado(Exception):
    pass


def formatos_suportados() -> list[str]:
    return sorted(EXTRATORES)


def processar_arquivo(caminho_absoluto: str, caminho_relativo: str) -> ExtractResponse:
    """Pipeline completo do Card 2: extracao especifica do formato -> limpeza ->
    chunking -> atribuicao de metadados. Retorna os chunks prontos para a etapa de
    indexacao vetorial (Card 3)."""
    extensao = Path(caminho_absoluto).suffix.lower()
    extrator = EXTRATORES.get(extensao)
    if extrator is None:
        raise FormatoNaoSuportado(
            f"Formato '{extensao}' nao suportado. Formatos aceitos: {formatos_suportados()}"
        )

    secoes = extrator(caminho_absoluto)
    secoes = limpar_documento(secoes)
    chunks_brutos = dividir_em_chunks(secoes)

    metadados_doc = obter_metadados(caminho_relativo)

    chunks: list[Chunk] = []
    for i, bruto in enumerate(chunks_brutos):
        chunk_id = hashlib.sha1(f"{caminho_relativo}:{i}".encode()).hexdigest()[:16]
        metadata = ChunkMetadata(
            arquivo=caminho_relativo,
            categoria=metadados_doc["categoria"],
            area_responsavel=metadados_doc["area_responsavel"],
            formato=extensao.lstrip("."),
            fonte_origem=metadados_doc["fonte_origem"],
            status=metadados_doc["status"],
            ultima_atualizacao=metadados_doc["ultima_atualizacao"],
            localizacao=bruto.localizacao,
            chunk_index=i,
            estrategia_chunking=bruto.estrategia,
        )
        chunks.append(Chunk(chunk_id=chunk_id, texto=bruto.texto, metadata=metadata))

    return ExtractResponse(arquivo=caminho_relativo, total_chunks=len(chunks), chunks=chunks)
