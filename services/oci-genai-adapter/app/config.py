import os

OCI_REGION = os.environ.get("OCI_REGION", "sa-saopaulo-1")
OCI_COMPARTMENT_ID = os.environ.get("OCI_COMPARTMENT_ID", "")
OCI_EMBED_MODEL_ID = os.environ.get("OCI_EMBED_MODEL_ID", "cohere.embed-multilingual-v3.0")
OCI_CHAT_MODEL_ID = os.environ.get("OCI_CHAT_MODEL_ID", "meta.llama-3.3-70b-instruct")
OCI_RERANK_MODEL_ID = os.environ.get("OCI_RERANK_MODEL_ID", "cohere.rerank-v4.0-fast")
OCI_INFERENCE_ENDPOINT = f"https://inference.generativeai.{OCI_REGION}.oci.oraclecloud.com"
