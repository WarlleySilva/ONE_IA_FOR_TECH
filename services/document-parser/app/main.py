import logging
import shutil
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from .telemetry import configurar_telemetria
from .metadata import limpar_cache_catalogo
from .models import ExtractResponse
from .pipeline import FormatoNaoSuportado, formatos_suportados, processar_arquivo

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="document-parser",
    description=(
        "Microsservico do Card 2 (Processamento e extracao de conteudo) do Agente de "
        "IA Corporativo da Alura Corp. Extrai, limpa e divide em chunks documentos nos "
        "8 formatos suportados: PDF, Word, Excel, PowerPoint, Markdown, CSV, JSON e HTML."
    ),
    version="1.0.0",
)

configurar_telemetria(app)


@app.get("/health")
def health():
    return {"status": "ok", "formatos_suportados": formatos_suportados()}


@app.post("/catalogo/recarregar")
def recarregar_catalogo():
    """Forca a releitura do docs/catalogo.csv (usado apos atualizar o catalogo sem
    reiniciar o servico)."""
    limpar_cache_catalogo()
    return {"status": "catalogo recarregado"}


@app.post("/extract", response_model=ExtractResponse)
async def extract(
    file: UploadFile = File(...),
    caminho_relativo: str | None = Form(default=None),
):
    """Recebe um documento (multipart/form-data) e devolve os chunks prontos para
    indexacao vetorial, com metadados de categoria/area/fonte anexados.

    `caminho_relativo` deve ser o caminho do arquivo dentro de docs/ (ex:
    'rh/politica-onboarding.md'), usado para buscar os metadados no catalogo. Se
    omitido, usa o nome do arquivo enviado e os metadados caem no valor padrao.
    """
    caminho_relativo = caminho_relativo or file.filename
    sufixo = Path(file.filename).suffix.lower()

    with tempfile.NamedTemporaryFile(suffix=sufixo, delete=True) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp.flush()

        try:
            resultado = processar_arquivo(tmp.name, caminho_relativo)
        except FormatoNaoSuportado as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    return resultado
