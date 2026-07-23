import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .telemetry import configurar_telemetria
from .indexacao import ArquivoNaoEncontrado, ArquivoNaoSuportado, reindexar_arquivo, remover_arquivo

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="indexer",
    description=(
        "Pipeline de atualizacao do agente (Card 6): reindexa ou remove um unico "
        "arquivo de docs/ no vector store. Usado tanto pelo workflow N8N disparado "
        "pelo webhook de push do GitHub (reindexacao incremental quase em tempo real) "
        "quanto por scripts/index_corpus.py (reindexacao em lote do corpus inteiro)."
    ),
    version="1.0.0",
)

configurar_telemetria(app)


class ArquivoRequest(BaseModel):
    arquivo: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/reindex")
def reindex(req: ArquivoRequest):
    try:
        total_chunks = reindexar_arquivo(req.arquivo)
    except ArquivoNaoSuportado as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ArquivoNaoEncontrado as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        logging.exception("Falha ao reindexar %s", req.arquivo)
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {"arquivo": req.arquivo, "chunks": total_chunks}


@app.post("/remover")
def remover(req: ArquivoRequest):
    try:
        removidos = remover_arquivo(req.arquivo)
    except Exception as exc:
        logging.exception("Falha ao remover %s", req.arquivo)
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {"arquivo": req.arquivo, "chunks_removidos": removidos}
