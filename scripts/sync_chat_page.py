"""Sincroniza n8n/chat-page/index.html com o node "Responder - Pagina" do workflow
"Agente IA Corporativo - Chat (Card 6)" no N8N.

A pagina do chat e servida via um node Respond to Webhook desse workflow (nao existe
deploy estatico separado) - esse script existe pra esse HTML nunca ficar so dentro do
N8N sem estar versionado no Git, o que ja causou um bug dificil de rastrear (fix
aplicado direto via API, sem o arquivo fonte correspondente no repo).

Uso:
    N8N_BASE_URL=... N8N_API_TOKEN=... python scripts/sync_chat_page.py
"""
import json
import os
from pathlib import Path

import requests

N8N_BASE_URL = os.environ["N8N_BASE_URL"]
N8N_API_TOKEN = os.environ["N8N_API_TOKEN"]
WORKFLOW_ID = os.environ.get("CHAT_WORKFLOW_ID", "aNZriXSgmWVZzTEA")
NODE_NAME = "Responder - Pagina"

HEADERS = {"X-N8N-API-KEY": N8N_API_TOKEN, "Content-Type": "application/json"}
PAGINA_HTML = (Path(__file__).resolve().parents[1] / "n8n" / "chat-page" / "index.html").read_text(encoding="utf-8")


def main():
    resp = requests.get(f"{N8N_BASE_URL}/api/v1/workflows/{WORKFLOW_ID}", headers=HEADERS)
    resp.raise_for_status()
    workflow = resp.json()

    node = next((n for n in workflow["nodes"] if n["name"] == NODE_NAME), None)
    if node is None:
        raise SystemExit(f"Node '{NODE_NAME}' nao encontrado no workflow {WORKFLOW_ID}")

    node["parameters"]["responseBody"] = PAGINA_HTML

    body = {
        "name": workflow["name"],
        "nodes": workflow["nodes"],
        "connections": workflow["connections"],
        # o GET devolve settings com campos extras (availableInMCP, binaryMode...)
        # que o PUT rejeita com 400 "must NOT have additional properties"
        "settings": {"executionOrder": workflow["settings"].get("executionOrder", "v1")},
    }
    resp = requests.put(f"{N8N_BASE_URL}/api/v1/workflows/{WORKFLOW_ID}", headers=HEADERS, data=json.dumps(body))
    resp.raise_for_status()
    print(f"Pagina sincronizada com sucesso (workflow '{workflow['name']}').")


if __name__ == "__main__":
    main()
