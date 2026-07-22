# Catálogo de Documentos — Card 1: Coleta e Organização

Este documento registra as decisões da etapa de **coleta e organização de documentos**
(Card 1 do board), aplicadas ao cenário fictício da **Alura Corp**, empresa usada como
contexto para este projeto.

O detalhamento arquivo a arquivo (categoria, área responsável, formato, fonte, status e
data da última atualização) está em [`catalogo.csv`](./catalogo.csv) — esse CSV também é
usado como metadado pelo pipeline de ingestão (Card 2/3), permitindo filtrar buscas por
categoria e saber quem é o responsável por manter cada documento atualizado.

## 1. Mapeamento das fontes

Para este projeto, simulamos o cenário real de uma empresa: os documentos "nascem"
espalhados por diferentes áreas e sistemas. Mapeamos as seguintes origens fictícias:

| Origem | Tipo de documento |
|---|---|
| Wiki interno de RH | Políticas de onboarding e benefícios |
| ERP interno / Financeiro | DRE, política de despesas |
| Wiki interno de Operações | Manuais de atendimento |
| Planejamento estratégico anual | OKRs |
| Repositório jurídico | NDA, contratos |
| CRM interno | Tabela de preços, base de clientes |
| Documentação técnica de APIs | Endpoints internos |
| Relatórios de auditoria | Checklist ISO 27001 |
| Intranet | Comunicados e newsletters |

Em um cenário real, esse mapeamento seria feito conversando com cada área (RH,
Financeiro, Jurídico etc.) para descobrir onde guardam seus documentos oficiais
(Google Drive, SharePoint, sistemas internos, e-mails arquivados).

## 2. Categorias definidas

As categorias usadas seguem a sugestão do desafio e viram **metadado** (coluna
`categoria` no catálogo), usado depois para filtro de busca:

- Recursos Humanos
- Financeiro e Contábil
- Operacional
- Estratégico
- Legal e Compliance
- Marketing e Comercial
- Dados e Sistemas
- Qualidade
- Comunicação Interna

## 3. Curadoria de qualidade

Critérios aplicados para o que entra na base:

- Apenas a **versão oficial vigente** de cada política (sem rascunhos ou versões antigas).
- Sem documentos duplicados/redundantes.
- Sem conteúdo irrelevante para perguntas de colaboradores (anotações pessoais, testes).
- A base de clientes (`dados_sistemas/base_clientes.xlsx`) é uma **amostra anonimizada**,
  já que dados reais de clientes não fariam sentido em um repositório público.

## 4. Ownership (responsáveis)

Cada categoria tem uma área dona, registrada na coluna `area_responsavel` do catálogo.
É essa área que aprovaria a entrada de novos documentos e seria avisada quando um
conteúdo precisasse de atualização. Exemplo: RH é dono de tudo em `docs/rh/`, Jurídico
é dono de tudo em `docs/legal/`.

## 5. Acesso e permissões

O agente é **aberto a todos os colaboradores** — não há restrição de quem pode perguntar.
O que precisa de controle é o acesso de **leitura** do pipeline de ingestão às fontes
(pastas, sistemas), para buscar e atualizar os documentos sem depender de envio manual.

## 6. Processo de ingestão inicial

Para este projeto, adotamos uma **combinação** dos dois modelos citados no card:

1. **Upload manual inicial** (usado agora): os documentos ficam versionados em `docs/`
   dentro deste repositório, servindo de seed para a base de conhecimento do agente.
2. **Ingestão automática** (construída nas próximas etapas): um workflow no N8N
   processa esta pasta (e, no futuro, fontes conectadas via API) e mantém a base vetorial
   sincronizada — ver Card 2 (processamento/extração) e Card 3 (indexação vetorial).

## Formatos cobertos

Todos os 8 formatos exigidos pelo desafio estão representados no corpus de exemplo:

| Formato | Arquivo de exemplo |
|---|---|
| Markdown | `rh/politica-onboarding.md` |
| CSV | `financeiro/dre_2025.csv` |
| PDF | `financeiro/politica_despesas.pdf` |
| Word (DOCX) | `legal/contrato_prestacao_servicos.docx` |
| Excel (XLSX) | `dados_sistemas/base_clientes.xlsx` |
| PowerPoint (PPTX) | `marketing/pitch_deck.pptx` |
| JSON | `dados_sistemas/api_endpoints.json` |
| HTML | `comunicacao/newsletter_julho2026.html` |

Os arquivos binários (PDF/DOCX/XLSX/PPTX) foram gerados de forma reprodutível pelo script
[`scripts/generate_sample_docs.py`](../scripts/generate_sample_docs.py).
