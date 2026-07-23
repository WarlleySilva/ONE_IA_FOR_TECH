import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .telemetry import configurar_telemetria
from . import config
from .retrieval import recuperar

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="retriever",
    description=(
        "Camada de recuperacao do agente (Card 4): embeda a pergunta do colaborador, "
        "busca por similaridade semantica no pgvector com filtro de metadados, "
        "reranqueia os candidatos com um modelo dedicado da OCI Generative AI e monta "
        "o bloco de contexto pronto para o prompt do LLM (Card 5)."
    ),
    version="1.0.0",
)

configurar_telemetria(app)


class RetrieveRequest(BaseModel):
    pergunta: str
    categoria: str | None = None
    status: str | None = None
    top_k_busca: int | None = None
    top_k_final: int | None = None


@app.get("/health")
def health():
    return {"status": "ok", "top_k_busca": config.TOP_K_BUSCA, "top_k_final": config.TOP_K_FINAL}


@app.post("/retrieve")
def retrieve(req: RetrieveRequest):
    try:
        resultado = recuperar(
            pergunta=req.pergunta,
            categoria=req.categoria,
            status=req.status,
            top_k_busca=req.top_k_busca or config.TOP_K_BUSCA,
            top_k_final=req.top_k_final or config.TOP_K_FINAL,
        )
    except Exception as exc:
        logging.exception("Falha na camada de recuperacao")
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return resultado
