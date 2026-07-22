from docx import Document

from .base import Section

HEADING_STYLES = {"Heading 1", "Heading 2", "Heading 3", "Title"}


def extrair_docx(caminho: str) -> list[Section]:
    """Extrai o texto do Word preservando a estrutura de titulos/paragrafos: cada secao
    delimitada por um titulo (Heading) vira uma Section propria, o que ajuda o chunking
    por estrutura logica a nao cortar uma clausula/paragrafo ao meio."""
    doc = Document(caminho)

    secoes: list[Section] = []
    titulo_atual = "Introducao"
    buffer: list[str] = []

    def fechar_secao():
        texto = "\n".join(buffer).strip()
        if texto:
            secoes.append(Section(localizacao=f"secao: {titulo_atual}", texto=texto))

    for paragrafo in doc.paragraphs:
        texto_paragrafo = paragrafo.text.strip()
        if not texto_paragrafo:
            continue

        if paragrafo.style.name in HEADING_STYLES:
            fechar_secao()
            titulo_atual = texto_paragrafo
            buffer = [texto_paragrafo]
        else:
            buffer.append(texto_paragrafo)

    fechar_secao()

    # tabelas (quando existirem) viram secoes proprias, linha a linha
    for idx_tabela, tabela in enumerate(doc.tables, start=1):
        linhas_texto = []
        cabecalho = [c.text.strip() for c in tabela.rows[0].cells] if tabela.rows else []
        for linha in tabela.rows[1:]:
            valores = [c.text.strip() for c in linha.cells]
            pares = ", ".join(f"{h}: {v}" for h, v in zip(cabecalho, valores))
            linhas_texto.append(pares)
        if linhas_texto:
            secoes.append(Section(
                localizacao=f"tabela {idx_tabela}",
                texto="\n".join(linhas_texto),
            ))

    return secoes
