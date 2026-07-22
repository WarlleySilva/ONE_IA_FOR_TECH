"""Gera os documentos de exemplo em formatos binarios (PDF, DOCX, XLSX, PPTX)
para o corpus de demonstracao da Alura Corp (empresa ficticia usada no challenge).

Uso: python scripts/generate_sample_docs.py
"""
from pathlib import Path

from docx import Document
from openpyxl import Workbook
from openpyxl.styles import Font
from pptx import Presentation
from pptx.util import Inches, Pt
from fpdf import FPDF

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"


def gerar_pdf_politica_despesas():
    pdf = FPDF()
    pdf.add_page()
    pdf.set_left_margin(15)
    pdf.set_right_margin(15)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Politica de Despesas Corporativas - Alura Corp")
    pdf.ln(14)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "1. Objetivo")
    pdf.ln(10)
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 6, new_x="LMARGIN", text=(
        "Definir limites e regras para reembolso de despesas corporativas incorridas "
        "por colaboradores no exercicio de suas funcoes."
    ))
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "2. Limites por categoria")
    pdf.ln(10)
    pdf.set_font("Helvetica", "", 11)
    limites = [
        "Alimentacao em viagem: ate R$ 120,00 por dia",
        "Hospedagem: ate R$ 350,00 por noite (capitais) ou R$ 220,00 (demais cidades)",
        "Transporte por aplicativo: sem limite fixo, sujeito a aprovacao do gestor",
        "Material de escritorio: ate R$ 200,00 por mes sem aprovacao previa",
    ]
    for item in limites:
        pdf.multi_cell(0, 6, f"- {item}", new_x="LMARGIN")
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "3. Processo de reembolso")
    pdf.ln(10)
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 6, new_x="LMARGIN", text=(
        "Despesas devem ser lancadas no sistema Notus em ate 30 dias corridos apos "
        "a data de ocorrencia, com nota fiscal ou recibo anexado. Reembolsos aprovados "
        "sao pagos na folha do mes seguinte."
    ))
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "4. Despesas nao reembolsaveis")
    pdf.ln(10)
    pdf.set_font("Helvetica", "", 11)
    nao_reembolsaveis = [
        "Multas de transito",
        "Consumo de alcool",
        "Despesas pessoais nao relacionadas ao trabalho",
    ]
    for item in nao_reembolsaveis:
        pdf.multi_cell(0, 6, f"- {item}", new_x="LMARGIN")

    out = DOCS / "financeiro" / "politica_despesas.pdf"
    pdf.output(str(out))
    print(f"Gerado: {out}")


def gerar_docx_contrato():
    doc = Document()
    doc.add_heading("Contrato de Prestacao de Servicos - Alura Corp", level=1)

    doc.add_heading("Clausula 1 - Objeto", level=2)
    doc.add_paragraph(
        "O presente contrato tem por objeto a prestacao de servicos de tecnologia "
        "pela CONTRATADA em favor da Alura Corp ('CONTRATANTE'), conforme escopo "
        "descrito no Anexo I."
    )

    doc.add_heading("Clausula 2 - Prazo", level=2)
    doc.add_paragraph(
        "O presente contrato vigora pelo prazo de 12 (doze) meses, renovavel "
        "automaticamente por igual periodo, salvo manifestacao contraria de "
        "qualquer das partes com 30 dias de antecedencia."
    )

    doc.add_heading("Clausula 3 - Valores e Pagamento", level=2)
    doc.add_paragraph(
        "O valor mensal do contrato e de R$ 25.000,00 (vinte e cinco mil reais), "
        "com pagamento ate o 5o dia util do mes subsequente a prestacao do servico."
    )

    doc.add_heading("Clausula 4 - Confidencialidade", level=2)
    doc.add_paragraph(
        "As partes se obrigam a manter sigilo sobre informacoes confidenciais "
        "trocadas durante a vigencia deste contrato, nos termos do NDA padrao "
        "da Alura Corp e da LGPD (Lei 13.709/2018)."
    )

    doc.add_heading("Clausula 5 - Rescisao", level=2)
    doc.add_paragraph(
        "O contrato podera ser rescindido a qualquer tempo, mediante aviso previo "
        "de 30 dias, ou imediatamente em caso de descumprimento contratual "
        "comprovado por qualquer das partes."
    )

    doc.add_heading("Clausula 6 - Foro", level=2)
    doc.add_paragraph("Fica eleito o foro da comarca de Sao Paulo/SP.")

    out = DOCS / "legal" / "contrato_prestacao_servicos.docx"
    doc.save(str(out))
    print(f"Gerado: {out}")


def gerar_xlsx_base_clientes():
    wb = Workbook()
    ws = wb.active
    ws.title = "Base de Clientes"

    headers = ["id_cliente", "nome_empresa", "segmento", "plano", "mrr_reais", "data_inicio", "status"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    clientes = [
        (1, "TechNova Solucoes", "Tecnologia", "Enterprise", 8500, "2024-02-10", "Ativo"),
        (2, "Grupo Vertice Educacao", "Educacao", "Business", 4200, "2024-05-22", "Ativo"),
        (3, "Cooperativa AgroSul", "Agronegocio", "Business", 3900, "2024-07-01", "Ativo"),
        (4, "Fintech Rapidus", "Financeiro", "Enterprise", 12000, "2023-11-15", "Ativo"),
        (5, "Comercial Bomtempo", "Varejo", "Starter", 900, "2025-01-08", "Cancelado"),
        (6, "Instituto Saude Viva", "Saude", "Business", 5100, "2024-09-30", "Ativo"),
        (7, "Logística Trilha Norte", "Logistica", "Enterprise", 9800, "2025-03-12", "Ativo"),
        (8, "EduPrime Cursos", "Educacao", "Starter", 1200, "2025-04-02", "Inadimplente"),
    ]
    for row in clientes:
        ws.append(row)

    for col in ws.columns:
        max_len = max(len(str(c.value)) for c in col)
        ws.column_dimensions[col[0].column_letter].width = max_len + 3

    out = DOCS / "dados_sistemas" / "base_clientes.xlsx"
    wb.save(str(out))
    print(f"Gerado: {out}")


def gerar_pptx_pitch_deck():
    prs = Presentation()

    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "Alura Corp"
    slide.placeholders[1].text = "Pitch Deck Comercial 2026 - Solucoes de IA Corporativa"

    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "O Problema"
    tf = slide.placeholders[1].text_frame
    tf.text = "Colaboradores perdem horas procurando informacao em documentos internos espalhados"
    tf.add_paragraph().text = "Times de RH, Financeiro e Juridico sao sobrecarregados com perguntas repetitivas"
    tf.add_paragraph().text = "Conhecimento critico fica preso em silos e pessoas-chave"

    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Nossa Solucao"
    tf = slide.placeholders[1].text_frame
    tf.text = "Agente de IA corporativo com busca em linguagem natural"
    tf.add_paragraph().text = "Integra PDF, Word, Excel, PowerPoint, Markdown, CSV, JSON e HTML"
    tf.add_paragraph().text = "Disponivel 24/7 para todos os colaboradores, sem fila de atendimento"

    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Planos e Precos"
    tf = slide.placeholders[1].text_frame
    tf.text = "Starter: ate 50 colaboradores - R$ 900/mes"
    tf.add_paragraph().text = "Business: ate 300 colaboradores - R$ 4.200/mes"
    tf.add_paragraph().text = "Enterprise: colaboradores ilimitados - a partir de R$ 8.500/mes"

    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Resultados Esperados"
    tf = slide.placeholders[1].text_frame
    tf.text = "Reducao de ate 40% no tempo gasto buscando informacao interna"
    tf.add_paragraph().text = "Reducao de chamados repetitivos para RH e Financeiro"
    tf.add_paragraph().text = "Onboarding de novos colaboradores mais rapido"

    out = DOCS / "marketing" / "pitch_deck.pptx"
    prs.save(str(out))
    print(f"Gerado: {out}")


if __name__ == "__main__":
    gerar_pdf_politica_despesas()
    gerar_docx_contrato()
    gerar_xlsx_base_clientes()
    gerar_pptx_pitch_deck()
