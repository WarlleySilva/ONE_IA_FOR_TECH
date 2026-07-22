import csv
import json
import re

from bs4 import BeautifulSoup

from .base import Section

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)")
_MD_SYNTAX_RE = re.compile(r"(\*\*|__|\*|`)")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_TABELA_SEPARADOR_RE = re.compile(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?$")


def _limpar_linha_markdown(linha: str) -> str:
    linha = _MD_LINK_RE.sub(r"\1", linha)
    linha = _MD_SYNTAX_RE.sub("", linha)
    linha = re.sub(r"^[-*]\s+", "- ", linha)
    return linha.strip()


def _eh_linha_tabela(linha: str) -> bool:
    linha = linha.strip()
    return linha.startswith("|") and linha.count("|") >= 2


def _celulas(linha: str) -> list[str]:
    return [c.strip() for c in linha.strip().strip("|").split("|")]


def _converter_tabela(linhas_tabela: list[str]) -> list[str]:
    """Converte uma tabela Markdown (com pipes) em frases 'coluna: valor', no mesmo
    espirito da conversao aplicada a Excel/Word, ja que uma tabela nao deve ser tratada
    como texto corrido."""
    linhas_dado = [l for l in linhas_tabela if not _TABELA_SEPARADOR_RE.match(l.strip())]
    if not linhas_dado:
        return []

    cabecalho = _celulas(linhas_dado[0])
    frases = []
    for linha in linhas_dado[1:]:
        valores = _celulas(linha)
        frases.append(", ".join(f"{h}: {v}" for h, v in zip(cabecalho, valores) if h))
    return frases


def extrair_markdown(caminho: str) -> list[Section]:
    """Markdown ja e um formato legivel; o principal aqui e remover a sintaxe tecnica
    (**negrito**, links, backticks) mantendo o conteudo, converter tabelas em frases
    'coluna: valor' e usar os titulos (#, ##...) para segmentar em secoes, preservando
    a estrutura logica do documento."""
    with open(caminho, encoding="utf-8") as f:
        linhas = f.readlines()

    secoes: list[Section] = []
    titulo_atual = "Introducao"
    buffer: list[str] = []
    buffer_tabela: list[str] = []

    def fechar_tabela():
        nonlocal buffer_tabela
        if buffer_tabela:
            buffer.extend(_converter_tabela(buffer_tabela))
            buffer_tabela = []

    def fechar_secao():
        fechar_tabela()
        texto = "\n".join(buffer).strip()
        if texto:
            secoes.append(Section(localizacao=f"secao: {titulo_atual}", texto=texto))

    for linha in linhas:
        linha_bruta = linha.strip()

        if _eh_linha_tabela(linha_bruta):
            buffer_tabela.append(linha_bruta)
            continue
        fechar_tabela()

        m = _HEADING_RE.match(linha_bruta)
        if m:
            fechar_secao()
            titulo_atual = m.group(2).strip()
            buffer = [titulo_atual]
        else:
            limpa = _limpar_linha_markdown(linha)
            if limpa:
                buffer.append(limpa)

    fechar_secao()
    return secoes


def extrair_csv(caminho: str) -> list[Section]:
    """Converte cada linha da planilha CSV numa frase compreensivel, repetindo o nome
    de cada coluna junto do valor (ex: 'trimestre: Q1 2025, receita_bruta: 4200000'),
    ja que uma tabela tem logica diferente de texto corrido."""
    secoes: list[Section] = []
    with open(caminho, encoding="utf-8", newline="") as f:
        leitor = csv.DictReader(f)
        for i, linha in enumerate(leitor, start=2):  # linha 1 e o cabecalho
            texto = ", ".join(f"{campo}: {valor}" for campo, valor in linha.items() if campo)
            if texto.strip():
                secoes.append(Section(localizacao=f"linha {i}", texto=texto))
    return secoes


def _flatten_json(valor, caminho_atual: str) -> list[Section]:
    secoes: list[Section] = []

    if isinstance(valor, dict):
        escalares = {k: v for k, v in valor.items() if not isinstance(v, (dict, list))}
        aninhados = {k: v for k, v in valor.items() if isinstance(v, (dict, list))}

        if escalares:
            texto = ", ".join(f"{k}: {v}" for k, v in escalares.items())
            secoes.append(Section(localizacao=caminho_atual or "raiz", texto=texto))

        for chave, sub_valor in aninhados.items():
            novo_caminho = f"{caminho_atual}.{chave}" if caminho_atual else chave
            secoes.extend(_flatten_json(sub_valor, novo_caminho))

    elif isinstance(valor, list):
        for i, item in enumerate(valor):
            secoes.extend(_flatten_json(item, f"{caminho_atual}[{i}]"))

    else:
        secoes.append(Section(localizacao=caminho_atual or "raiz", texto=f"{caminho_atual}: {valor}"))

    return secoes


def extrair_json(caminho: str) -> list[Section]:
    """Converte a estrutura de dados do JSON em frases compreensiveis, uma Section por
    objeto (ex: cada item de uma lista de endpoints), mantendo o caminho (path) da chave
    original como localizacao para facilitar auditoria depois."""
    with open(caminho, encoding="utf-8") as f:
        dados = json.load(f)
    return _flatten_json(dados, "")


def extrair_html(caminho: str) -> list[Section]:
    """Remove as tags HTML mantendo o conteudo legivel, usando os titulos (h1-h6) para
    segmentar em secoes, de forma analoga ao Markdown/Word."""
    with open(caminho, encoding="utf-8") as f:
        soup = BeautifulSoup(f, "html.parser")

    for tag in soup(["script", "style"]):
        tag.decompose()

    secoes: list[Section] = []
    titulo_atual = soup.title.string.strip() if soup.title and soup.title.string else "Introducao"
    buffer: list[str] = []

    def fechar_secao():
        texto = "\n".join(buffer).strip()
        if texto:
            secoes.append(Section(localizacao=f"secao: {titulo_atual}", texto=texto))

    corpo = soup.body or soup
    for elemento in corpo.descendants:
        if getattr(elemento, "name", None) in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            fechar_secao()
            titulo_atual = elemento.get_text(strip=True)
            buffer = [titulo_atual]
        elif getattr(elemento, "name", None) in {"p", "li", "td"}:
            texto = elemento.get_text(strip=True)
            if texto:
                buffer.append(texto)

    fechar_secao()
    return secoes
