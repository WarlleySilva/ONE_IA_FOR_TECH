from dataclasses import dataclass

from .extractors.base import Section

TAMANHO_MAX_CHUNK = 900
SOBREPOSICAO = 120


@dataclass
class ChunkBruto:
    texto: str
    localizacao: str
    estrategia: str


def _dividir_tamanho_fixo(texto: str, tamanho: int, sobreposicao: int) -> list[str]:
    if len(texto) <= tamanho:
        return [texto]

    partes = []
    inicio = 0
    while inicio < len(texto):
        fim = min(inicio + tamanho, len(texto))
        partes.append(texto[inicio:fim].strip())
        if fim == len(texto):
            break
        inicio = fim - sobreposicao
    return [p for p in partes if p]


def dividir_em_chunks(
    secoes: list[Section],
    tamanho_max: int = TAMANHO_MAX_CHUNK,
    sobreposicao: int = SOBREPOSICAO,
) -> list[ChunkBruto]:
    """Estrategia primaria: 1 chunk por secao logica do documento (pagina, slide, secao,
    linha...), que preserva melhor o sentido do trecho. Quando uma secao e maior que o
    limite (ex: uma pagina de PDF muito densa), cai para divisao por tamanho fixo com
    sobreposicao, para nao cortar uma ideia no meio nem estourar o contexto do LLM."""
    chunks: list[ChunkBruto] = []

    for secao in secoes:
        if len(secao.texto) <= tamanho_max:
            chunks.append(ChunkBruto(
                texto=secao.texto,
                localizacao=secao.localizacao,
                estrategia="estrutura_logica",
            ))
        else:
            partes = _dividir_tamanho_fixo(secao.texto, tamanho_max, sobreposicao)
            for i, parte in enumerate(partes, start=1):
                chunks.append(ChunkBruto(
                    texto=parte,
                    localizacao=f"{secao.localizacao} (parte {i}/{len(partes)})",
                    estrategia="tamanho_fixo_com_sobreposicao",
                ))

    return chunks
