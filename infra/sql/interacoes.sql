-- Card 6: manutencao continua - monitoramento de qualidade e feedback
-- Cada pergunta respondida pelo agente (via answer-generator) vira uma linha aqui,
-- gravada pelo workflow de chat do N8N. Serve de base para as metricas citadas no
-- card: taxa de perguntas sem resposta, feedback negativo e tempo de resposta.

CREATE TABLE IF NOT EXISTS interacoes (
    id                   BIGSERIAL PRIMARY KEY,
    sessao_id            TEXT NOT NULL,
    pergunta             TEXT NOT NULL,
    resposta             TEXT NOT NULL,
    encontrado           BOOLEAN NOT NULL,
    confianca            REAL,
    fontes               JSONB NOT NULL DEFAULT '[]',
    avaliacao            TEXT CHECK (avaliacao IN ('positivo', 'negativo')),
    tempo_resposta_ms    INTEGER,
    criado_em            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_interacoes_sessao ON interacoes (sessao_id);
CREATE INDEX IF NOT EXISTS idx_interacoes_encontrado ON interacoes (encontrado);
CREATE INDEX IF NOT EXISTS idx_interacoes_criado_em ON interacoes (criado_em);
