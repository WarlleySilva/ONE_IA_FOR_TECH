# Manutenção Contínua — Card 6

Este documento registra os processos que mantêm o agente da Alura Corp confiável depois
do lançamento: como a base de conhecimento se atualiza sozinha, quem cura o conteúdo, e
como o time acompanha e melhora a qualidade das respostas ao longo do tempo.

## 0. Página do chat (`n8n/chat-page/index.html`)

A interface de chat é servida por um node "Respond to Webhook" dentro do próprio
workflow N8N — não existe um deploy estático separado. Para que o HTML nunca fique
**só** dentro do N8N sem estar versionado (isso já causou um bug: um fix aplicado direto
via API, sem o arquivo correspondente no repo, some na próxima vez que alguém mexer no
workflow pela UI), o fonte fica em `n8n/chat-page/index.html` e é sincronizado com o
node via `python scripts/sync_chat_page.py` (`N8N_BASE_URL`/`N8N_API_TOKEN` do `.env`).
Qualquer alteração na página deve ser feita no arquivo e sincronizada por esse script,
nunca só editada direto na UI do N8N.

## 1. Pipeline de atualização de documentos

A base vetorial se atualiza sozinha a cada mudança em `docs/`, sem depender de rodar o
script de indexação manualmente:

```
push no GitHub → webhook → N8N (workflow "Reindexacao") → indexer → document-parser + oci-genai-adapter → rag-postgres
```

- O workflow **"Agente IA Corporativo - Reindexacao (Card 6)"** no N8N recebe o payload
  de push do GitHub num webhook (`/webhook/agente-reindex`), valida um token compartilhado
  (`GITHUB_WEBHOOK_TOKEN` no `.env`) e responde imediatamente (o processamento roda em
  segundo plano — pushes com muitos arquivos não fazem o GitHub esperar/expirar).
- Extrai de `commits[].added/modified/removed` só os caminhos dentro de `docs/`, e chama
  o serviço **indexer** (`services/indexer`, porta 8040) arquivo por arquivo:
  `POST /reindex` (criado ou modificado) ou `POST /remover` (removido do repo).
- Se `docs/catalogo.csv` mudou no mesmo push, chama antes
  `POST document-parser:8000/catalogo/recarregar` — sem isso o `document-parser` continua
  servindo metadados antigos em cache (ver nota abaixo).
- `scripts/index_corpus.py` (reindexação em lote do corpus inteiro) chama esse mesmo
  serviço `indexer`, então a lógica de extração/embedding/gravação existe em um único
  lugar — o pipeline incremental e o batch nunca divergem.

**Configurar o webhook no GitHub** (repo → Settings → Webhooks → Add webhook):

| Campo | Valor |
|---|---|
| Payload URL | `https://n8n-prod.wslabsapps.com.br/webhook/agente-reindex?token=<GITHUB_WEBHOOK_TOKEN do .env>` |
| Content type | `application/json` |
| Eventos | Apenas `push` |

> Gotcha conhecido: o `document-parser` cacheia `docs/catalogo.csv` em memória
> (`@lru_cache`). Editar o CSV sem passar pelo pipeline de push (ex: editar direto no
> servidor) exige chamar `POST document-parser:8000/catalogo/recarregar` manualmente,
> senão documentos novos são indexados com metadados padrão (`status: Nao curado`), que
> o filtro padrão do retriever (`Oficial vigente`) silenciosamente exclui da busca.

## 2. Curadoria de conteúdo

Cada categoria em `docs/catalogo.csv` tem uma `area_responsavel` (RH, Financeiro,
Jurídico etc. — ver [`CATALOGO.md`](./CATALOGO.md)). Essa mesma área é responsável por
revisar periodicamente se os documentos da sua categoria continuam sendo a versão
oficial vigente:

- Revisão trimestral sugerida (alinhar com cada área — políticas de RH e Jurídico mudam
  com menos frequência que preços/OKRs, que valem revisão mensal).
- Ao atualizar um documento, a área também atualiza a linha correspondente em
  `catalogo.csv` (campo `ultima_atualizacao`, e `status` se o documento deixou de ser a
  versão vigente) — isso é o que aciona o `document-parser` a recarregar o metadado
  correto no próximo push.
- Documentos com `status` diferente de `Oficial vigente` (ex: `Modelo padrao`, `Amostra
  anonimizada`) ficam fora do filtro padrão do agente — controle deliberado do Card 1
  para não responder com base em rascunho/versão não oficial.

## 3. Monitoramento de qualidade

Toda pergunta respondida pelo `answer-generator` é registrada na tabela `interacoes`
(`infra/sql/interacoes.sql`) no `rag-postgres`, incluindo se a base encontrou resposta,
a confiança (score de rerank), o tempo de resposta e o feedback do colaborador (quando
dado pelo botão 👍/👎 na interface). Consultas úteis:

```sql
-- taxa de perguntas sem resposta nos ultimos 30 dias
select
  round(100.0 * count(*) filter (where not encontrado) / count(*), 1) as pct_sem_resposta
from interacoes
where criado_em > now() - interval '30 days';

-- feedback negativo recente, com a pergunta que gerou
select pergunta, resposta, confianca, criado_em
from interacoes
where avaliacao = 'negativo'
order by criado_em desc
limit 20;

-- tempo medio de resposta
select avg(tempo_resposta_ms) from interacoes where criado_em > now() - interval '7 days';
```

## 4. Ciclo de melhoria

- **Perguntas recorrentes sem resposta** (`encontrado = false` repetido para o mesmo
  tema) indicam lacuna de conteúdo → sinal para a área responsável (sugerida no próprio
  fallback, a partir de `docs/contatos_areas.csv`) criar/atualizar um documento.
- **Feedback negativo em perguntas com `encontrado = true`** indica problema na geração
  ou na recuperação, não na cobertura da base → ajustar o prompt do
  `answer-generator` (`services/answer-generator/app/generation.py`) ou os parâmetros de
  busca do `retriever` (`TOP_K_BUSCA`, `TOP_K_FINAL`, `LIMIAR_RELEVANCIA`).
- Ambos os sinais vêm da mesma tabela `interacoes`, então a revisão periódica (sugestão:
  quinzenal) é uma única consulta, não um processo separado por tipo de problema.

## 5. Atualização do modelo

Os modelos usados (chat, embedding, rerank) são configuráveis via variável de ambiente
no `oci-genai-adapter` (`OCI_CHAT_MODEL_ID`, `OCI_EMBED_MODEL_ID`, `OCI_RERANK_MODEL_ID`
— ver `services/oci-genai-adapter/app/config.py`), não hardcoded, exatamente para
permitir trocar de versão sem alterar código. Antes de promover um modelo novo para
produção:

1. Rodar o mesmo conjunto de perguntas de validação usado nos Cards 4/5 contra o modelo
   novo (via `answer-generator` apontando pra um `oci-genai-adapter` de teste com o
   `model` novo passado explicitamente na chamada).
2. Comparar taxa de `encontrado`, uso de citações válidas e, se possível, uma amostra de
   feedback humano, antes de trocar a variável de ambiente em produção.
3. Trocar o embedding model exige reindexar o corpus inteiro (`scripts/index_corpus.py`)
   — embeddings de modelos diferentes não são comparáveis entre si no mesmo índice
   HNSW.
