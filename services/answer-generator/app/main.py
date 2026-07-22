import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from . import config
from .generation import gerar_resposta

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="answer-generator",
    description=(
        "Camada de geracao do agente (Card 5): envia a pergunta e o contexto recuperado "
        "(Card 4) ao LLM, exige citacao por numero de trecho para validar que a resposta "
        "tem respaldo real na base (sem alucinacao de fonte), aplica um limiar de "
        "confianca sobre o score de rerank e recorre a uma resposta de fallback com "
        "sugestao de contato da area quando a base nao cobre a pergunta."
    ),
    version="1.0.0",
)


class AnswerRequest(BaseModel):
    pergunta: str
    categoria: str | None = None
    status: str | None = None
    top_k_busca: int | None = None
    top_k_final: int | None = None


@app.get("/health")
def health():
    return {"status": "ok", "limiar_relevancia": config.LIMIAR_RELEVANCIA}


@app.post("/answer")
def answer(req: AnswerRequest):
    try:
        resultado = gerar_resposta(
            pergunta=req.pergunta,
            categoria=req.categoria,
            status=req.status,
            top_k_busca=req.top_k_busca,
            top_k_final=req.top_k_final,
        )
    except Exception as exc:
        logging.exception("Falha na camada de geracao")
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return resultado
