from pptx import Presentation

from .base import Section


def extrair_pptx(caminho: str) -> list[Section]:
    """Extrai o texto de cada slide junto com as notas do apresentador, que costumam
    ter contexto adicional importante (ex: dados de suporte a um bullet do slide)."""
    prs = Presentation(caminho)
    secoes: list[Section] = []

    for i, slide in enumerate(prs.slides, start=1):
        textos_slide = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                texto = shape.text_frame.text.strip()
                if texto:
                    textos_slide.append(texto)

        notas = ""
        if slide.has_notes_slide:
            notas = (slide.notes_slide.notes_text_frame.text or "").strip()

        corpo = "\n".join(textos_slide)
        if notas:
            corpo = f"{corpo}\n[Notas do apresentador: {notas}]"

        if corpo.strip():
            secoes.append(Section(localizacao=f"slide {i}", texto=corpo.strip()))

    return secoes
