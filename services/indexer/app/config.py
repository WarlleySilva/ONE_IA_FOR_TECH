import os
from pathlib import Path

DOCUMENT_PARSER_URL = os.environ.get("DOCUMENT_PARSER_URL", "http://document-parser:8000")
OCI_ADAPTER_URL = os.environ.get("OCI_ADAPTER_URL", "http://oci-genai-adapter:8010")
PG_DSN = os.environ["PG_DSN"]

DOCS_DIR = Path(os.environ.get("DOCS_DIR", "/docs"))
FORMATOS_SUPORTADOS = {".pdf", ".docx", ".xlsx", ".pptx", ".md", ".csv", ".json", ".html", ".htm"}
ARQUIVOS_IGNORADOS = {"CATALOGO.md", "catalogo.csv", "contatos_areas.csv"}
