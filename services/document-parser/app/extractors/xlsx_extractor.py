from openpyxl import load_workbook

from .base import Section


def extrair_xlsx(caminho: str) -> list[Section]:
    """Converte cada planilha em texto estruturado: uma Section por bloco de linhas,
    repetindo o cabecalho de coluna em cada linha (ex: 'nome_empresa: TechNova,
    segmento: Tecnologia, mrr_reais: 8500'), ja que tabelas nao tem a mesma logica de
    texto corrido e o cabecalho sozinho nao carrega significado sem o valor associado."""
    wb = load_workbook(caminho, data_only=True)
    secoes: list[Section] = []

    for sheet in wb.worksheets:
        linhas = list(sheet.iter_rows(values_only=True))
        if not linhas:
            continue

        cabecalho = [str(c) if c is not None else "" for c in linhas[0]]
        for i, linha in enumerate(linhas[1:], start=2):
            valores = [str(v) if v is not None else "" for v in linha]
            if not any(valores):
                continue
            texto = ", ".join(
                f"{col}: {val}" for col, val in zip(cabecalho, valores) if col
            )
            secoes.append(Section(
                localizacao=f"planilha '{sheet.title}', linha {i}",
                texto=texto,
            ))

    return secoes
