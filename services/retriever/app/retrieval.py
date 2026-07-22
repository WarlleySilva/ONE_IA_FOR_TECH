import psycopg2
import requests

from . import config


def embedar_pergunta(pergunta: str) -> list[float]:
    """Mesma etapa 1 do card: a pergunta passa pelo MESMO modelo de embedding usado
    na indexacao (Card 3), com input_type=SEARCH_QUERY (o par de SEARCH_DOCUMENT usado
    ao indexar os chunks) - vetores dos dois lados so sao comparaveis assim."""
    resp = requests.post(
        f"{config.OCI_ADAPTER_URL}/v1/embeddings",
        json={"input": pergunta, "input_type": "SEARCH_QUERY"},
    )
    resp.raise_for_status()
    return resp.json()["data"][0]["embedding"]


def buscar_candidatos(
    vetor_pergunta: list[float],
    categoria: str | None,
    status: str | None,
    top_k: int,
) -> list[dict]:
    """Etapas 2+3 do card: busca semantica (distancia de cosseno via indice HNSW),
    com filtro por metadados aplicado antes de calcular a similaridade - restringe o
    espaco de busca a categoria pedida e descarta versoes nao vigentes."""
    condicoes = []
    parametros: list = []

    if categoria:
        condicoes.append("categoria = %s")
        parametros.append(categoria)
    if status:
        condicoes.append("status = %s")
        parametros.append(status)

    where_clause = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""

    sql = f"""
        SELECT chunk_id, texto, arquivo, categoria, area_responsavel, formato,
               fonte_origem, status, ultima_atualizacao, localizacao,
               embedding <=> %s::vector AS distancia
        FROM document_chunks
        {where_clause}
        ORDER BY distancia
        LIMIT %s
    """
    parametros_finais = [str(vetor_pergunta), *parametros, top_k]

    with psycopg2.connect(config.PG_DSN) as conn, conn.cursor() as cur:
        cur.execute(sql, parametros_finais)
        colunas = [desc[0] for desc in cur.description]
        return [dict(zip(colunas, linha)) for linha in cur.fetchall()]


def reranquear(pergunta: str, candidatos: list[dict], top_k_final: int) -> list[dict]:
    """Etapa 4 do card: reavalia os N candidatos da busca vetorial ampla contra a
    pergunta completa com um modelo de rerank (mais lento, mais preciso), retendo
    so os top_k_final mais relevantes de fato."""
    if not candidatos:
        return []

    resp = requests.post(
        f"{config.OCI_ADAPTER_URL}/v1/rerank",
        json={
            "query": pergunta,
            "documents": [c["texto"] for c in candidatos],
            "top_n": min(top_k_final, len(candidatos)),
        },
    )
    resp.raise_for_status()

    resultados = []
    for item in resp.json()["results"]:
        candidato = dict(candidatos[item["index"]])
        candidato["relevance_score"] = item["relevance_score"]
        resultados.append(candidato)

    return resultados


def montar_contexto(trechos: list[dict]) -> str:
    """Etapa 5 do card: organiza os trechos finais num bloco de texto com seus
    metadados de origem, pronto para entrar no prompt do LLM (Card 5)."""
    blocos = []
    for t in trechos:
        cabecalho = f"[Fonte: {t['arquivo']} | {t['categoria']} | {t['localizacao']} | atualizado em {t['ultima_atualizacao']}]"
        blocos.append(f"{cabecalho}\n{t['texto']}")
    return "\n\n---\n\n".join(blocos)


def recuperar(
    pergunta: str,
    categoria: str | None = None,
    status: str | None = None,
    top_k_busca: int = config.TOP_K_BUSCA,
    top_k_final: int = config.TOP_K_FINAL,
) -> dict:
    status_filtro = status if status is not None else config.STATUS_PADRAO

    vetor = embedar_pergunta(pergunta)
    candidatos = buscar_candidatos(vetor, categoria, status_filtro, top_k_busca)
    trechos = reranquear(pergunta, candidatos, top_k_final)
    contexto = montar_contexto(trechos)

    return {"contexto": contexto, "trechos": trechos}
