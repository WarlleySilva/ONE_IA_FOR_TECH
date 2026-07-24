# Agente de IA Corporativo — Alura Corp

Projeto do desafio **Alura x Oracle "Challenge Alura Agentes"**: um agente de IA que
responde perguntas de colaboradores com base nos documentos internos da empresa,
sempre citando a fonte e recusando responder quando a base não cobre o assunto.

O cenário é fictício: **Alura Corp**, uma empresa simulada usada como contexto pra
mapear documentos reais de RH, Financeiro, Jurídico, Marketing, Operacional, Dados,
Qualidade e Comunicação Interna (ver [`docs/CATALOGO.md`](docs/CATALOGO.md)).

## Testar agora

**Chat público**: https://chat-one-ia.wslabsapps.com.br/

Rodando de verdade na OCI (não é print estático) — pergunte algo como *"quantos dias de
descanso remunerado eu tenho por ano?"* ou *"qual o e-mail do jurídico?"*.

<img width="1677" height="1025" alt="image" src="https://github.com/user-attachments/assets/1dbfabf5-51d1-4c74-9538-d2546c74a548" />

*(evidência de execução completa, incluindo a linha correspondente registrada no banco,
em [`docs/REGISTRO_EXECUCAO.md`](docs/REGISTRO_EXECUCAO.md))*

## Arquitetura

Agente construído como uma cadeia de microsserviços Python/FastAPI, orquestrada pelo
N8N (que também é a interface de chat), rodando na OCI:

**Arquitetura**: https://one-ai-arquitetura.wslabsapps.com.br/

<img width="2542" height="978" alt="image" src="https://github.com/user-attachments/assets/f96f099d-834d-4581-9c29-301fc2d2ed08" />


```
docs/ (corpus + catalogo.csv)
   │  push no GitHub
   ▼
indexer ──► document-parser ──► oci-genai-adapter (OCI Generative AI) ──► rag-postgres (pgvector)
                                                                                │
colaborador ──► N8N (AI Agent + memoria Redis) ──[tool]──► answer-generator ──► retriever ─┘
                                                │
                                          interacoes (historico/auditoria)
```

O chat é um **AI Agent** do N8N (modelo Cohere + memória de conversa em Redis) com uma
única ferramenta: o `answer-generator` inteiro. O modelo só decide quando chamar a
ferramenta e reformula perguntas de continuação usando o histórico — geração, citação e
validação continuam 100% no `answer-generator` (ver
[`docs/MANUTENCAO.md`](docs/MANUTENCAO.md#01-chat-com-ai-agent-memória-de-conversa-e-função-das-ferramentas)).

| Serviço | Card | O que faz |
|---|---|---|
| `document-parser` | 2 | Extrai, limpa e divide em chunks os 8 formatos suportados |
| `oci-genai-adapter` | 3 | Shim OpenAI-compatível na frente da OCI Generative AI (embeddings/chat/rerank), auth via Instance Principal |
| `retriever` | 4 | Busca vetorial + filtro de metadados + rerank, monta o contexto |
| `answer-generator` | 5, 6 | Gera a resposta citando fonte, controla alucinação, registra histórico/feedback |
| `indexer` | 6 | Reindexação incremental por arquivo (usada pelo webhook de push do GitHub) |
| `rag-postgres` | 3 | Postgres + pgvector, vector store dedicado |

Todos os serviços rodam só na rede interna `wslabs_shared`, sem porta publicada — a
única superfície pública é o N8N.

Os 5 serviços são instrumentados com **OpenTelemetry**: traces distribuídos
(pergunta → retriever → adapter → SQL) e logs correlacionados por `trace_id`, com o
nome do colaborador como atributo do trace — exportados para Tempo/Loki/Grafana
(stack otel-lgtm na mesma instância). Detalhes na seção "Observabilidade técnica" de
[`docs/MANUTENCAO.md`](docs/MANUTENCAO.md#31-observabilidade-técnica-traces-e-logs).

## As 8 etapas do desafio

| # | Etapa | Registro |
|---|---|---|
| 1 | Coleta e organização de documentos | [`docs/CATALOGO.md`](docs/CATALOGO.md) |
| 2 | Processamento e extração de conteúdo | `services/document-parser` |
| 3 | Indexação vetorial | `services/oci-genai-adapter`, `infra/sql/init_pgvector.sql` |
| 4 | Camada de recuperação (RAG) | `services/retriever` |
| 5 | Geração e validação de respostas | `services/answer-generator` |
| 6 | Implantação, interface e manutenção | [`docs/MANUTENCAO.md`](docs/MANUTENCAO.md) |
| 7 | Deploy na nuvem OCI | [`docs/DEPLOY.md`](docs/DEPLOY.md) |
| 8 | Registro de execução | [`docs/REGISTRO_EXECUCAO.md`](docs/REGISTRO_EXECUCAO.md) |

## Stack

Python/FastAPI · N8N · OCI Generative AI (Cohere embed/rerank, Llama 3.3 70B) · OCI
Compute · Postgres + pgvector · Docker Compose (gerenciado via Komodo) · GitHub webhooks
· OpenTelemetry (Tempo/Loki/Grafana)

## Rodar localmente

Os serviços esperam a rede docker `wslabs_shared` e as variáveis de `.env` (não
versionado — ver comentários em cada `services/*/app/config.py` pra saber quais são
obrigatórias). Build de cada serviço:

```bash
docker build -t <servico>:latest services/<servico>
```

Reindexar o corpus inteiro (requer `document-parser`, `oci-genai-adapter` e `indexer`
já no ar):

```bash
python scripts/index_corpus.py
```
