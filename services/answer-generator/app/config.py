import os

RETRIEVER_URL = os.environ.get("RETRIEVER_URL", "http://retriever:8020")
OCI_ADAPTER_URL = os.environ.get("OCI_ADAPTER_URL", "http://oci-genai-adapter:8010")
PG_DSN = os.environ["PG_DSN"]

TOP_K_BUSCA_PADRAO = int(os.environ.get("TOP_K_BUSCA", "20"))
TOP_K_FINAL_PADRAO = int(os.environ.get("TOP_K_FINAL", "5"))

# abaixo deste score de rerank (0-1), a busca nao encontrou nada relevante o
# suficiente para arriscar gerar uma resposta - aciona o fallback sem chamar o LLM
LIMIAR_RELEVANCIA = float(os.environ.get("LIMIAR_RELEVANCIA", "0.3"))

# piso mais baixo, so para a sugestao de area/contato no fallback: mesmo sem confianca
# para responder, um candidato "proximo" (entre este piso e LIMIAR_RELEVANCIA) ainda
# costuma indicar a area certa - abaixo dele o candidato e ruido, e sugerir uma area a
# partir dai seria mais enganoso do que nao sugerir nada
LIMIAR_SUGESTAO_CONTATO = float(os.environ.get("LIMIAR_SUGESTAO_CONTATO", "0.15"))
