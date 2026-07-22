import logging
from functools import lru_cache

import oci
from oci.generative_ai_inference import GenerativeAiInferenceClient
from oci.generative_ai_inference.models import (
    AssistantMessage,
    ChatDetails,
    EmbedTextDetails,
    GenericChatRequest,
    OnDemandServingMode,
    RerankTextDetails,
    SystemMessage,
    TextContent,
    UserMessage,
)

from . import config

logger = logging.getLogger(__name__)

_ROLE_PARA_CLASSE = {
    "user": UserMessage,
    "assistant": AssistantMessage,
    "system": SystemMessage,
}


@lru_cache(maxsize=1)
def _obter_cliente() -> GenerativeAiInferenceClient:
    """Autentica via Instance Principal: a propria identidade da instancia OCI onde
    este container roda, sem nenhuma chave de API para gerenciar ou vazar. Requer que
    a instancia esteja num Dynamic Group com policy liberando 'use generative-ai-family'."""
    signer = oci.auth.signers.InstancePrincipalsSecurityTokenSigner()
    return GenerativeAiInferenceClient(
        config={"region": config.OCI_REGION},
        signer=signer,
        service_endpoint=config.OCI_INFERENCE_ENDPOINT,
    )


def gerar_embeddings(
    textos: list[str],
    input_type: str = "SEARCH_DOCUMENT",
    model_id: str | None = None,
) -> list[list[float]]:
    """input_type='SEARCH_DOCUMENT' ao indexar chunks (Card 3);
    input_type='SEARCH_QUERY' ao embedar a pergunta do colaborador (Card 4)."""
    cliente = _obter_cliente()
    detalhes = EmbedTextDetails(
        inputs=textos,
        serving_mode=OnDemandServingMode(model_id=model_id or config.OCI_EMBED_MODEL_ID),
        compartment_id=config.OCI_COMPARTMENT_ID,
        input_type=input_type,
        truncate="END",
    )
    resposta = cliente.embed_text(embed_text_details=detalhes)
    return resposta.data.embeddings


def rerank(
    pergunta: str,
    documentos: list[str],
    top_n: int | None = None,
    model_id: str | None = None,
) -> list[dict]:
    """Reranqueia os candidatos da busca vetorial (Card 4): reavalia cada documento
    contra a pergunta completa com um modelo mais lento e mais preciso que a busca
    por cosseno, retornando (index, relevance_score) ordenados por relevancia real."""
    cliente = _obter_cliente()
    detalhes = RerankTextDetails(
        input=pergunta,
        documents=documentos,
        top_n=top_n or len(documentos),
        serving_mode=OnDemandServingMode(model_id=model_id or config.OCI_RERANK_MODEL_ID),
        compartment_id=config.OCI_COMPARTMENT_ID,
    )
    resposta = cliente.rerank_text(rerank_text_details=detalhes)
    return [
        {"index": item.index, "relevance_score": item.relevance_score}
        for item in resposta.data.document_ranks
    ]


def _mensagem_oci(mensagem: dict):
    classe = _ROLE_PARA_CLASSE.get(mensagem["role"], UserMessage)
    return classe(content=[TextContent(text=mensagem["content"])])


def chat(
    mensagens: list[dict],
    model_id: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 800,
) -> dict:
    cliente = _obter_cliente()
    chat_request = GenericChatRequest(
        api_format="GENERIC",
        messages=[_mensagem_oci(m) for m in mensagens],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    detalhes = ChatDetails(
        compartment_id=config.OCI_COMPARTMENT_ID,
        serving_mode=OnDemandServingMode(model_id=model_id or config.OCI_CHAT_MODEL_ID),
        chat_request=chat_request,
    )
    resposta = cliente.chat(chat_details=detalhes)
    escolha = resposta.data.chat_response.choices[0]
    texto = "".join(
        parte.text for parte in escolha.message.content if getattr(parte, "type", "TEXT") == "TEXT"
    )
    usage = oci.util.to_dict(resposta.data.chat_response.usage) if resposta.data.chat_response.usage else {}

    return {
        "texto": texto,
        "finish_reason": escolha.finish_reason,
        "usage": usage,
    }
