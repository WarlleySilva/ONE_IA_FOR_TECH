-- Card 3: Indexacao vetorial
-- Schema do vector store: cada chunk gerado no Card 2 vira uma linha aqui, com o
-- embedding (gerado via OCI Generative AI, modelo cohere.embed-multilingual-v3.0,
-- 1024 dimensoes) e os metadados de negocio herdados do catalogo do Card 1.

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS document_chunks (
    chunk_id             TEXT PRIMARY KEY,
    texto                TEXT NOT NULL,
    embedding             vector(1024),
    arquivo               TEXT NOT NULL,
    categoria             TEXT NOT NULL,
    area_responsavel      TEXT NOT NULL,
    formato               TEXT NOT NULL,
    fonte_origem          TEXT NOT NULL,
    status                TEXT NOT NULL,
    ultima_atualizacao    TEXT,
    localizacao           TEXT,
    chunk_index           INTEGER,
    estrategia_chunking   TEXT,
    criado_em             TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- indice HNSW: busca por similaridade (cosine) sem comparar com todos os vetores um a um
CREATE INDEX IF NOT EXISTS idx_document_chunks_embedding_hnsw
    ON document_chunks USING hnsw (embedding vector_cosine_ops);

-- indices tradicionais nos metadados, para filtrar antes/depois da busca semantica
CREATE INDEX IF NOT EXISTS idx_document_chunks_categoria ON document_chunks (categoria);
CREATE INDEX IF NOT EXISTS idx_document_chunks_arquivo ON document_chunks (arquivo);
CREATE INDEX IF NOT EXISTS idx_document_chunks_status ON document_chunks (status);
