import json

import psycopg2

from . import config


def registrar_interacao(
    sessao_id: str,
    pergunta: str,
    resultado: dict,
    tempo_resposta_ms: int,
) -> int:
    """Grava cada pergunta respondida (Card 6: monitoramento de qualidade) - a base
    para metricas como taxa de perguntas sem resposta e tempo de resposta, e para
    ligar o feedback do colaborador (positivo/negativo) a interacao que o gerou."""
    with psycopg2.connect(config.PG_DSN) as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO interacoes
                (sessao_id, pergunta, resposta, encontrado, confianca, fontes, tempo_resposta_ms)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                sessao_id,
                pergunta,
                resultado["resposta"],
                resultado["encontrado"],
                resultado["confianca"],
                json.dumps(resultado["fontes"]),
                tempo_resposta_ms,
            ),
        )
        interacao_id = cur.fetchone()[0]
        conn.commit()
    return interacao_id


def registrar_feedback(interacao_id: int, avaliacao: str) -> bool:
    with psycopg2.connect(config.PG_DSN) as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE interacoes SET avaliacao = %s WHERE id = %s",
            (avaliacao, interacao_id),
        )
        atualizado = cur.rowcount > 0
        conn.commit()
    return atualizado
