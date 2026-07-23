import logging
import time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .telemetry import configurar_telemetria
from . import config, oci_client

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="oci-genai-adapter",
    description=(
        "Adaptador compativel com a API da OpenAI, na frente da OCI Generative AI. "
        "Autentica via Instance Principal (identidade da propria instancia OCI), sem "
        "chaves de API para gerenciar. Permite que o N8N use os nodes nativos "
        "'OpenAI Chat Model' / 'Embeddings OpenAI' apontando para este servico."
    ),
    version="1.0.0",
)

configurar_telemetria(app)


class MensagemChat(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str | None = None
    messages: list[MensagemChat]
    temperature: float | None = 0.2
    max_tokens: int | None = 800


class EmbeddingsRequest(BaseModel):
    model: str | None = None
    input: str | list[str]
    input_type: str | None = None  # SEARCH_DOCUMENT (default) ou SEARCH_QUERY


class RerankRequest(BaseModel):
    model: str | None = None
    query: str
    documents: list[str]
    top_n: int | None = None


@app.get("/health")
def health():
    return {
        "status": "ok",
        "chat_model": config.OCI_CHAT_MODEL_ID,
        "embed_model": config.OCI_EMBED_MODEL_ID,
        "region": config.OCI_REGION,
    }


@app.post("/v1/chat/completions")
def chat_completions(req: ChatCompletionRequest):
    try:
        resultado = oci_client.chat(
            mensagens=[m.model_dump() for m in req.messages],
            model_id=req.model,
            temperature=req.temperature,
            max_tokens=req.max_tokens,
        )
    except Exception as exc:
        logging.exception("Falha ao chamar OCI Generative AI (chat)")
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "id": f"oci-chat-{int(time.time() * 1000)}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": req.model or config.OCI_CHAT_MODEL_ID,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": resultado["texto"]},
                "finish_reason": (resultado["finish_reason"] or "stop").lower(),
            }
        ],
        "usage": resultado["usage"],
    }


@app.post("/v1/embeddings")
def embeddings(req: EmbeddingsRequest):
    textos = [req.input] if isinstance(req.input, str) else req.input

    try:
        vetores = oci_client.gerar_embeddings(
            textos=textos,
            input_type=req.input_type or "SEARCH_DOCUMENT",
            model_id=req.model,
        )
    except Exception as exc:
        logging.exception("Falha ao chamar OCI Generative AI (embeddings)")
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "object": "list",
        "model": req.model or config.OCI_EMBED_MODEL_ID,
        "data": [
            {"object": "embedding", "index": i, "embedding": vetor}
            for i, vetor in enumerate(vetores)
        ],
        "usage": {"prompt_tokens": 0, "total_tokens": 0},
    }


@app.post("/v1/rerank")
def rerank(req: RerankRequest):
    try:
        resultados = oci_client.rerank(
            pergunta=req.query,
            documentos=req.documents,
            top_n=req.top_n,
            model_id=req.model,
        )
    except Exception as exc:
        logging.exception("Falha ao chamar OCI Generative AI (rerank)")
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "model": req.model or config.OCI_RERANK_MODEL_ID,
        "results": resultados,
    }
