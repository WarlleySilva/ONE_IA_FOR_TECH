# Deploy — Card 7

Este documento registra as decisões de infraestrutura da etapa de publicação do agente
na Oracle Cloud Infrastructure. O card lista várias opções (Vault, VCN/LB/NSG dedicados,
Object Storage, OKE) deixando explícito que **nenhuma delas é obrigatória** — só é
obrigatório usar pelo menos 1 serviço OCI no processo. Este projeto usa dois:
**OCI Generative AI** (Cards 3-5, ver `services/oci-genai-adapter`) e **OCI Compute** (a
instância onde tudo abaixo roda).

## Containerização

Cada etapa do pipeline (`document-parser`, `oci-genai-adapter`, `retriever`, `indexer`,
`answer-generator`) já era uma imagem Docker desde os Cards 2-6, construída localmente a
partir do `Dockerfile` de cada serviço em `services/`. Este card não muda isso — formaliza
como esses containers, até então subidos via `docker run` avulso, ficam gerenciados de
forma reproduzível.

## Compute: uma única instância, sem OKE

Optamos por **OCI Compute + Docker Compose** em vez de Container Instances ou OKE. Razão:
o volume de perguntas de um agente de conhecimento interno de uma empresa não justifica
escalonamento automático de cluster, e a instância já existente (`N8N-PROD`,
`sa-saopaulo-1`) tem capacidade sobrando para os 6 containers do projeto — nenhum deles
publica porta ao host, todos ficam só na rede interna `wslabs_shared`, alcançáveis por
nome de container. Introduzir OKE aqui adicionaria complexidade operacional sem ganho
real de confiabilidade nesse volume de uso.

## Gerenciamento: Komodo, não OCI DevOps

Os containers são gerenciados como stack pelo **Komodo** (orquestrador que já roda na
mesma instância, cuidando de outros serviços do usuário), não pelo console da OCI. O
stack (`docker-compose.yml` + `.env`) vive no repositório privado
`github.com/WarlleySilva/wslabs-stacks/agente-ia-corporativo` — privado porque, ao
contrário deste repositório, ele contém credenciais reais de produção diretamente no
`.env` (mesmo padrão usado pelos outros stacks do usuário nesse repo). Não é publicado
aqui por não fazer sentido misturar infraestrutura pessoal multi-projeto com o código do
desafio.

Serviços do stack e suas imagens:

| Serviço | Imagem | Porta interna |
|---|---|---|
| `rag-postgres` | `pgvector/pgvector:pg16` | 5432 |
| `document-parser` | `document-parser:latest` (build local) | 8000 |
| `oci-genai-adapter` | `oci-genai-adapter:latest` (build local) | 8010 |
| `retriever` | `retriever:latest` (build local) | 8020 |
| `answer-generator` | `answer-generator:latest` (build local) | 8030 |
| `indexer` | `indexer:latest` (build local) | 8040 |

As 5 imagens próprias usam `pull_policy: never` — não existe registry (OCIR não entrou
no escopo deste card), então **atualizar o código exige rebuild manual na instância**:

```bash
cd /home/alura/ONE && git pull
docker build -t <servico>:latest services/<servico>
# redeploy do stack (recria so os containers cujo config/imagem mudou):
# via Komodo UI, ou via API: {"type":"DeployStack","params":{"stack":"agente-ia-corporativo"}}
```

Isso é o principal trade-off de não ter CI/CD (ver seção abaixo): a atualização de código
é manual, diferente da atualização de *documentos*, que já é 100% automática desde o
Card 6 (webhook do GitHub → reindexação).

## Armazenamento de documentos e banco vetorial

Os documentos originais ficam versionados em `docs/` neste repositório Git (não em OCI
Object Storage) — decisão do Card 1, mantida aqui: o corpus é pequeno, já precisa de
controle de versão para a curadoria (Card 6), e o pipeline de reindexação já reage a
mudanças no Git. O banco vetorial é **Postgres + pgvector rodando no mesmo Compute**
(`rag-postgres`), não Autonomous Database — decisão do Card 3, mantida: evita depender de
mais um serviço gerenciado só para uma tabela com HNSW, quando o Compute já está lá.

## Segredos: `.env`, não Vault

Credenciais (senha do Postgres, IDs de compartimento OCI) ficam em arquivos `.env`
versionados no repositório **privado** de infraestrutura (nunca neste repositório
público) — mesmo padrão já usado para os outros serviços do usuário. A única credencial
realmente sensível do lado da OCI Generative AI (autenticação do `oci-genai-adapter`) nem
existe como segredo: usa **Instance Principal**, a identidade da própria instância OCI,
sem chave de API para vazar (decisão do Card 3). Migrar para OCI Vault ficou fora do
escopo deste card — trade-off aceito diante do volume de segredos (poucos, já
segregados em repo privado) não justificar a complexidade adicional agora.

## Rede e segurança

Não foi criada uma VCN/Load Balancer/NSG dedicados para este projeto. Os 6 containers não
expõem porta nenhuma ao host — a única superfície pública é o N8N já existente
(`n8n-prod.wslabsapps.com.br`, exposto via Cloudflare Tunnel), que já tinha seu próprio
Load Balancer/rede configurados antes deste projeto começar. Adicionar um LB da OCI
dedicado exclusivamente ao tráfego interno *entre* os 6 containers não teria função —
eles já não são acessíveis de fora da rede Docker `wslabs_shared`.

## Observabilidade

Os 5 serviços exportam traces e logs (OpenTelemetry, via OTLP) para o stack
`observability-prod` (**otel-lgtm**: otel-collector + Tempo + Loki + Grafana), que já
roda na mesma instância gerenciado pelo Komodo, na mesma rede `wslabs_shared`. O Grafana
não é exposto publicamente (acesso só via `127.0.0.1:3000` na instância). O que é
coletado e como usar está na seção "Observabilidade técnica" de
[`docs/MANUTENCAO.md`](./MANUTENCAO.md#31-observabilidade-técnica-traces-e-logs).

## CI/CD

Fora do escopo deste card por decisão explícita (ver `docs/MANUTENCAO.md` para o que
*é* automático: a reindexação de documentos). O processo de atualização de **código** é
manual (seção "Gerenciamento" acima). Se viesse a ser construído, o caminho natural seria
GitHub Actions buildando as imagens e publicando no OCIR a cada push em `services/**`,
com o Komodo configurado para puxar a imagem nova do registry em vez de usar
`pull_policy: never`.
