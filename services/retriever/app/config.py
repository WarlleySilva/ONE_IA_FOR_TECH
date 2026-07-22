import os

OCI_ADAPTER_URL = os.environ.get("OCI_ADAPTER_URL", "http://oci-genai-adapter:8010")
PG_DSN = os.environ["PG_DSN"]

TOP_K_BUSCA = int(os.environ.get("TOP_K_BUSCA", "20"))  # candidatos da busca vetorial ampla
TOP_K_FINAL = int(os.environ.get("TOP_K_FINAL", "5"))   # trechos finais apos o rerank

# status usado por padrao quando o filtro nao especifica outro: descarta versoes
# antigas/nao curadas, mantendo so a versao oficial vigente de cada documento
STATUS_PADRAO = os.environ.get("STATUS_PADRAO", "Oficial vigente")
