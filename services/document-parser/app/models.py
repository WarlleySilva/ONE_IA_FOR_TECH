from pydantic import BaseModel


class ChunkMetadata(BaseModel):
    arquivo: str
    categoria: str
    area_responsavel: str
    formato: str
    fonte_origem: str
    status: str
    ultima_atualizacao: str
    localizacao: str
    chunk_index: int
    estrategia_chunking: str


class Chunk(BaseModel):
    chunk_id: str
    texto: str
    metadata: ChunkMetadata


class ExtractResponse(BaseModel):
    arquivo: str
    total_chunks: int
    chunks: list[Chunk]
