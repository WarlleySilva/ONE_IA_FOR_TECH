# Registro de Execução — Card 8

O agente roda em **nuvem** (OCI Compute, formalizado como stack Komodo no Card 7) desde
o Card 3 — nunca foi só uma POC local. Este documento explica como cada execução fica
registrada para auditoria, depuração e melhoria contínua, e onde está a evidência de
execução real na nuvem pedida pelo card.

## Rastreabilidade: quem perguntou o quê, com qual fonte, e qual resposta

Toda pergunta que passa pelo `answer-generator` grava uma linha na tabela `interacoes`
(`infra/sql/interacoes.sql`, `rag-postgres`) — decisão tomada já no Card 6, reaproveitada
aqui como o mecanismo de registro de execução do Card 8. Exemplo real, de uma pergunta
feita durante a validação deste projeto (não é dado de exemplo/mock):

```
id                | 4
sessao_id         | e0792762-da0c-45f1-a952-c68fd8b27851
pergunta          | qual o email do juridico?
resposta          | juridico@aluracorp.com.br
encontrado        | t
confianca         | 0.7237783
fontes            | [{"arquivo": "comunicacao/contatos_areas.md", "categoria": "Comunicacao Interna",
                  |   "localizacao": "secao: Contatos das Áreas — Alura Corp (parte 1/2)",
                  |   "ultima_atualizacao": "2026-07-22"}]
tempo_resposta_ms | 1115
avaliacao         | (null - colaborador nao avaliou essa)
criado_em         | 2026-07-22 14:21:18.672973+00
```

Cada campo cobre uma pergunta de auditoria diferente: `pergunta`/`resposta` (o que foi
perguntado e respondido), `fontes` (exatamente qual documento, seção e data de
atualização embasou a resposta — não só "usou algum documento"), `encontrado`/`confianca`
(se a base tinha resposta e o quão confiante foi a recuperação), `tempo_resposta_ms`
(latência), `sessao_id` (agrupa perguntas da mesma conversa) e `avaliacao` (feedback do
colaborador, quando dado). As consultas de auditoria/monitoramento sobre essa tabela
(taxa de perguntas sem resposta, feedback negativo, tempo médio) já estão documentadas em
[`MANUTENCAO.md`](./MANUTENCAO.md#3-monitoramento-de-qualidade).

## Por que uma tabela própria, e não CloudWatch/Azure Monitor/Cloud Logging

O card lista esses serviços porque são o padrão em AWS/GCP/Azure — este projeto está na
OCI, então o equivalente direto seria o **OCI Logging**. Optamos por manter o registro na
própria tabela `interacoes` (Postgres já usado como vector store, Card 3) em vez de
integrar o OCI Logging:

**Vantagens desta escolha**: os dados de execução (pergunta/resposta/fontes) são dados de
negócio estruturados, não texto de log solto — faz mais sentido consultá-los com SQL
direto (como nas queries de `MANUTENCAO.md`) do que buscá-los num serviço de log
genérico. Zero infraestrutura nova, zero custo adicional, e o dado já nasce com o schema
certo (JSON de fontes, não texto a parsear).

**Limitações aceitas**: sem retenção configurável automaticamente (hoje a tabela cresce
indefinidamente — rotação/arquivamento ficaria pra uma iteração futura) e sem alertas
automáticos por anomalia (as queries de monitoramento são consultadas sob demanda, não
push). Para esse porte de projeto (agente interno de uma empresa, não um serviço
de escala massiva), esse trade-off é aceitável; a seção "Ciclo de melhoria" de
`MANUTENCAO.md` já descreve o processo de revisão periódica que compensa a falta de
alertas automáticos.

A correlação com o comportamento técnico dos serviços (que era outra limitação desta
escolha) foi coberta depois por **traces e logs via OpenTelemetry**: cada pergunta gera
um trace distribuído pelos 5 serviços, com logs correlacionados por `trace_id` e o nome
do colaborador como atributo — ver a seção "Observabilidade técnica" de
`MANUTENCAO.md`. A tabela `interacoes` segue sendo o registro de *negócio*
(pergunta/resposta/feedback); traces/logs são o registro *técnico* da mesma execução.

## Versionamento

- **Código**: Git, este repositório (`github.com/WarlleySilva/ONE_IA_FOR_TECH`).
- **Documentos indexados**: também Git (`docs/`), com o campo `status` +
  `ultima_atualizacao` do catálogo (Card 1) funcionando como controle de versão de
  negócio — qual é a versão vigente de cada documento, e quando mudou. `DVC` não foi
  usado: o corpus é pequeno (16 arquivos, nenhum binário grande fora dos exemplos
  gerados) e já cabe inteiro e de forma eficiente no Git puro: não há ganho real de usar
  uma ferramenta adicional feita pra versionar datasets muito maiores.
- **Índice vetorial**: cada chunk em `document_chunks` carrega `arquivo` e
  `ultima_atualizacao`, então dá pra saber de qual versão do documento-fonte ele veio.
  Reindexação é sempre "apagar e reinserir" (Card 3/6), não incremental por chunk, então
  o índice nunca fica com uma mistura de chunks de versões diferentes do mesmo arquivo.
- **Modelos**: os IDs de modelo (chat/embedding/rerank) ficam como variável de ambiente
  no `oci-genai-adapter` (`docker-compose.yml` do stack, Card 7), versionados junto com o
  resto da configuração de infra — trocar de modelo é uma mudança versionada nesse
  arquivo, não uma alteração manual não rastreada.

## Evidência de execução na nuvem

Prints/vídeo da interface (`https://n8n-prod.wslabsapps.com.br/webhook/agente`) rodando
de verdade na OCI, com uma pergunta real sendo respondida, estão em
[`demo/`](./demo/). A pergunta feita nessa demonstração também fica registrada na tabela
`interacoes` como qualquer outra — a captura de tela e a linha da tabela documentam a
mesma execução por dois ângulos diferentes (interface e dado bruto).
