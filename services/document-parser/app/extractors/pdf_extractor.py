import logging

import pdfplumber

from .base import Section

logger = logging.getLogger(__name__)

MIN_CHARS_PARA_CONSIDERAR_NATIVO = 20


def _ocr_pagina(pagina) -> str:
    """Renderiza a pagina como imagem e roda OCR. Usado quando o PDF nao tem texto nativo
    (ex: documento escaneado). Falha de forma graciosa se tesseract/poppler nao estiverem
    instalados no ambiente (nesse caso a pagina fica marcada como nao processada)."""
    try:
        import pytesseract

        imagem = pagina.to_image(resolution=200).original
        texto = pytesseract.image_to_string(imagem, lang="por+eng")
        return texto.strip()
    except Exception as exc:  # tesseract/poppler ausente, imagem corrompida, etc.
        logger.warning("OCR indisponivel para a pagina: %s", exc)
        return "[OCR indisponivel - pagina escaneada nao pode ser processada neste ambiente]"


def extrair_pdf(caminho: str) -> list[Section]:
    secoes: list[Section] = []
    with pdfplumber.open(caminho) as pdf:
        for i, pagina in enumerate(pdf.pages, start=1):
            texto = (pagina.extract_text() or "").strip()

            if len(texto) < MIN_CHARS_PARA_CONSIDERAR_NATIVO:
                # provavel PDF escaneado (imagem) -> tenta OCR
                texto = _ocr_pagina(pagina)

            if texto:
                secoes.append(Section(localizacao=f"pagina {i}", texto=texto))

    return secoes
