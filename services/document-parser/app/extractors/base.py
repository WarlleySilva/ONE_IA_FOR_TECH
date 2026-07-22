from dataclasses import dataclass


@dataclass
class Section:
    """Um trecho logico do documento (pagina, slide, secao, linha...) antes da limpeza/chunking."""

    localizacao: str
    texto: str
