import json
import logging
import re

import requests

from . import config, contatos

logger = logging.getLogger(__name__)

MENSAGEM_FORA_DE_ESCOPO = "Não encontrei essa informação nos documentos disponíveis."

SYSTEM_PROMPT = """Você é o assistente de conhecimento interno da Alura Corp. Responda
SOMENTE com base nos trechos de documentos fornecidos pelo usuário — nunca use
conhecimento externo, suposições ou informações que não estejam literalmente nos trechos.

Cada trecho vem numerado entre colchetes, por exemplo [1], [2].

Regras obrigatórias:
1. Se a resposta não estiver clara ou completa nos trechos fornecidos, defina
   "encontrado" como false e deixe "resposta" e "trechos_usados" vazios. Não tente
   adivinhar, complementar ou generalizar a partir de conhecimento próprio.
2. Se encontrar a resposta, escreva um texto direto e claro em português, e liste em
   "trechos_usados" APENAS os números dos trechos que você realmente utilizou.
3. Nunca invente um número de trecho que não foi fornecido.
4. Responda ESTRITAMENTE em JSON válido, sem markdown, sem texto fora do JSON, exatamente
   neste formato:
   {"encontrado": true ou false, "resposta": "...", "trechos_usados": [1, 2]}
"""


def _montar_contexto_numerado(trechos: list[dict]) -> str:
    blocos = []
    for i, t in enumerate(trechos, start=1):
        cabecalho = (
            f"[{i}] Fonte: {t['arquivo']} | {t['categoria']} | {t['localizacao']} "
            f"| atualizado em {t['ultima_atualizacao']}"
        )
        blocos.append(f"{cabecalho}\n{t['texto']}")
    return "\n\n".join(blocos)


def _recuperar(pergunta: str, categoria, status, top_k_busca: int, top_k_final: int) -> list[dict]:
    resp = requests.post(
        f"{config.RETRIEVER_URL}/retrieve",
        json={
            "pergunta": pergunta,
            "categoria": categoria,
            "status": status,
            "top_k_busca": top_k_busca,
            "top_k_final": top_k_final,
        },
    )
    resp.raise_for_status()
    return resp.json()["trechos"]


def _parsear_json_llm(texto: str) -> dict:
    """O modelo as vezes envolve o JSON em ```json ... ``` mesmo quando instruido a nao
    fazer isso; extrai o primeiro bloco {...} do texto antes de decodificar."""
    match = re.search(r"\{.*\}", texto, re.DOTALL)
    bruto = match.group(0) if match else texto
    dado = json.loads(bruto)
    return {
        "encontrado": bool(dado.get("encontrado", False)),
        "resposta": str(dado.get("resposta") or "").strip(),
        "trechos_usados": [i for i in dado.get("trechos_usados", []) if isinstance(i, int)],
    }


def _chamar_llm(pergunta: str, trechos: list[dict]) -> dict:
    contexto = _montar_contexto_numerado(trechos)
    resp = requests.post(
        f"{config.OCI_ADAPTER_URL}/v1/chat/completions",
        json={
            "temperature": 0.1,
            "max_tokens": 800,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Pergunta: {pergunta}\n\nTrechos disponíveis:\n\n{contexto}"},
            ],
        },
    )
    resp.raise_for_status()
    texto = resp.json()["choices"][0]["message"]["content"]
    return _parsear_json_llm(texto)


def _maior_score(trechos: list[dict]) -> float:
    return max((t.get("relevance_score") or 0.0) for t in trechos) if trechos else 0.0


def _sugestao_contato(trechos_candidatos: list[dict]) -> str | None:
    """Quando a base nao tem confianca suficiente para responder, o candidato mais
    proximo (mesmo abaixo do limiar) ainda costuma indicar qual area trata do assunto -
    usamos so a area_responsavel dele, nunca o conteudo, para sugerir um contato real
    (Card 5, etapa 4). Se a area nao tiver contato cadastrado, nao sugere nada em vez de
    arriscar um contato incorreto."""
    if not trechos_candidatos or _maior_score(trechos_candidatos) < config.LIMIAR_SUGESTAO_CONTATO:
        return None
    area = trechos_candidatos[0].get("area_responsavel")
    contato = contatos.buscar(area) if area else None
    if not contato:
        return None
    return f"Pelo tema da pergunta, a área responsável provavelmente é **{area}** ({contato})."


def _resposta_fallback(trechos_candidatos: list[dict]) -> dict:
    mensagem = MENSAGEM_FORA_DE_ESCOPO
    sugestao = _sugestao_contato(trechos_candidatos)
    if sugestao:
        mensagem = f"{mensagem} {sugestao}"
    return {
        "encontrado": False,
        "resposta": mensagem,
        "fontes": [],
        "confianca": _maior_score(trechos_candidatos),
    }


def _formatar_fontes(trechos: list[dict], ids_usados: list[int]) -> list[dict]:
    """As referencias finais vem sempre dos METADADOS que ja tinhamos (Card 4), nunca do
    texto gerado pelo modelo - ele so escolhe QUAIS trechos usou, pelo numero; isso torna
    impossivel o LLM citar uma fonte que nao existe de fato na base (Card 5, etapa 2)."""
    fontes = []
    for i in ids_usados:
        if 1 <= i <= len(trechos):
            t = trechos[i - 1]
            fontes.append(
                {
                    "arquivo": t["arquivo"],
                    "categoria": t["categoria"],
                    "localizacao": t["localizacao"],
                    "ultima_atualizacao": t["ultima_atualizacao"],
                }
            )
    return fontes


def gerar_resposta(
    pergunta: str,
    categoria: str | None = None,
    status: str | None = None,
    top_k_busca: int | None = None,
    top_k_final: int | None = None,
) -> dict:
    trechos = _recuperar(
        pergunta,
        categoria,
        status,
        top_k_busca or config.TOP_K_BUSCA_PADRAO,
        top_k_final or config.TOP_K_FINAL_PADRAO,
    )

    if not trechos or _maior_score(trechos) < config.LIMIAR_RELEVANCIA:
        logger.info(
            "Confianca insuficiente (score=%.3f < limiar=%.3f); nao aciona o LLM.",
            _maior_score(trechos),
            config.LIMIAR_RELEVANCIA,
        )
        return _resposta_fallback(trechos)

    try:
        resultado_llm = _chamar_llm(pergunta, trechos)
    except (json.JSONDecodeError, AttributeError, KeyError) as exc:
        logger.warning("Resposta do LLM nao pode ser interpretada como JSON valido: %s", exc)
        return _resposta_fallback(trechos)

    if not resultado_llm["encontrado"]:
        return _resposta_fallback(trechos)

    ids_validos = [i for i in resultado_llm["trechos_usados"] if 1 <= i <= len(trechos)]
    if not ids_validos:
        # Verificacao de consistencia (Card 5, etapa 3): uma resposta "encontrado=true"
        # sem nenhuma citacao valida nos trechos recuperados nao tem respaldo verificavel
        # - descartamos em vez de entregar uma resposta sem fonte confirmada.
        logger.warning(
            "LLM respondeu 'encontrado=true' sem citar nenhum trecho valido; tratando como sem respaldo."
        )
        return _resposta_fallback(trechos)

    return {
        "encontrado": True,
        "resposta": resultado_llm["resposta"],
        "fontes": _formatar_fontes(trechos, ids_validos),
        "confianca": _maior_score(trechos),
    }
