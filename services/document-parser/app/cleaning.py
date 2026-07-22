import re
from collections import Counter

from .extractors.base import Section

_ESPACOS_RE = re.compile(r"[ \t]+")
_LINHAS_VAZIAS_RE = re.compile(r"\n{3,}")
_CONTROLE_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_NUMERO_PAGINA_RE = re.compile(
    r"^(p[aá]gina\s+\d+(\s*(de|/)\s*\d+)?|\d+\s*(de|/)\s*\d+|\d{1,4})$",
    re.IGNORECASE,
)

MIN_OCORRENCIAS_PARA_BOILERPLATE = 3
PROPORCAO_MINIMA_BOILERPLATE = 0.5


def _limpar_texto_basico(texto: str) -> str:
    texto = _CONTROLE_RE.sub("", texto)
    linhas_limpas = []
    for linha in texto.split("\n"):
        linha = _ESPACOS_RE.sub(" ", linha).strip()
        if _NUMERO_PAGINA_RE.match(linha):
            continue  # remove numeracao de pagina isolada
        linhas_limpas.append(linha)
    texto = "\n".join(l for l in linhas_limpas if l)
    texto = _LINHAS_VAZIAS_RE.sub("\n\n", texto)
    return texto.strip()


def _detectar_boilerplate(secoes: list[Section]) -> set[str]:
    """Identifica linhas que se repetem em varias secoes (cabecalhos/rodapes fixos,
    ex: 'Alura Corp - Confidencial' em toda pagina) para remove-las do conteudo."""
    if len(secoes) < MIN_OCORRENCIAS_PARA_BOILERPLATE:
        return set()

    contagem = Counter()
    for secao in secoes:
        linhas_unicas = {l.strip() for l in secao.texto.split("\n") if l.strip()}
        contagem.update(linhas_unicas)

    limite = max(MIN_OCORRENCIAS_PARA_BOILERPLATE, int(len(secoes) * PROPORCAO_MINIMA_BOILERPLATE))
    return {linha for linha, freq in contagem.items() if freq >= limite and len(linha) < 120}


def limpar_documento(secoes: list[Section]) -> list[Section]:
    """Limpeza em duas passadas: (1) por secao - espacos duplicados, numeracao de pagina,
    caracteres de controle; (2) entre secoes - remove cabecalhos/rodapes que se repetem
    em varias paginas/secoes do mesmo documento."""
    boilerplate = _detectar_boilerplate(secoes)

    resultado: list[Section] = []
    for secao in secoes:
        texto = _limpar_texto_basico(secao.texto)
        if boilerplate:
            linhas = [l for l in texto.split("\n") if l.strip() not in boilerplate]
            texto = "\n".join(linhas).strip()
        if texto:
            resultado.append(Section(localizacao=secao.localizacao, texto=texto))

    return resultado
