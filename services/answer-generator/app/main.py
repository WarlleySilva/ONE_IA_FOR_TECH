import logging
import time
import uuid

from fastapi import FastAPI, HTTPException
from opentelemetry import trace
from pydantic import BaseModel

from .telemetry import configurar_telemetria
from . import config
from .generation import gerar_resposta
from .historico import registrar_feedback, registrar_interacao

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="answer-generator",
    description=(
        "Camada de geracao do agente (Card 5): envia a pergunta e o contexto recuperado "
        "(Card 4) ao LLM, exige citacao por numero de trecho para validar que a resposta "
        "tem respaldo real na base (sem alucinacao de fonte), aplica um limiar de "
        "confianca sobre o score de rerank e recorre a uma resposta de fallback com "
        "sugestao de contato da area quando a base nao cobre a pergunta. Tambem registra "
        "cada interacao (Card 6: monitoramento de qualidade e feedback do colaborador)."
    ),
    version="1.1.0",
)

configurar_telemetria(app)


class AnswerRequest(BaseModel):
    pergunta: str
    colaborador: str | None = None
    sessao_id: str | None = None
    categoria: str | None = None
    status: str | None = None
    top_k_busca: int | None = None
    top_k_final: int | None = None


class FeedbackRequest(BaseModel):
    interacao_id: int
    avaliacao: str


@app.get("/health")
def health():
    return {"status": "ok", "limiar_relevancia": config.LIMIAR_RELEVANCIA}


@app.post("/answer")
def answer(req: AnswerRequest):
    inicio = time.monotonic()

    # identifica o colaborador no trace (Tempo) e nos logs (Loki); "anonimo"
    # quando o chat nao informou o nome
    colaborador = (req.colaborador or "").strip() or "anonimo"
    span = trace.get_current_span()
    span.set_attribute("colaborador", colaborador)
    span.set_attribute("enduser.id", colaborador)
    logging.info(
        "Pergunta recebida",
        extra={"colaborador": colaborador, "sessao_id": req.sessao_id or "", "pergunta": req.pergunta},
    )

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

    tempo_resposta_ms = int((time.monotonic() - inicio) * 1000)
    sessao_id = req.sessao_id or str(uuid.uuid4())

    try:
        interacao_id = registrar_interacao(sessao_id, req.pergunta, resultado, tempo_resposta_ms)
    except Exception:
        logging.exception("Falha ao registrar interacao no historico (resposta segue normalmente)")
        interacao_id = None

    return {**resultado, "sessao_id": sessao_id, "interacao_id": interacao_id}


@app.post("/feedback")
def feedback(req: FeedbackRequest):
    if req.avaliacao not in ("positivo", "negativo"):
        raise HTTPException(status_code=422, detail="avaliacao deve ser 'positivo' ou 'negativo'")

    try:
        atualizado = registrar_feedback(req.interacao_id, req.avaliacao)
    except Exception as exc:
        logging.exception("Falha ao registrar feedback")
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    if not atualizado:
        raise HTTPException(status_code=404, detail="interacao_id nao encontrado")

    return {"status": "ok"}
