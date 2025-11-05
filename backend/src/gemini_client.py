"""
Cliente Gemini (Google Generative Language API) para inferir schema de arquivos.

Uso: quando GEMINI_API_KEY estiver configurada, podemos chamar o Gemini para
identificar tipo de arquivo e mapeamento de colunas. Retorna JSON estruturado.
"""

from __future__ import annotations

import os
import json
from typing import Any, Dict, List

import requests


GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
)


class GeminiClient:
    def __init__(self, api_key: str | None = None, model: str | None = None, timeout: int = 60) -> None:
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY não configurada no ambiente")
        self.model = model or "gemini-1.5-flash"
        self.timeout = timeout

    def analyze_schema(self, columns: List[str], sample: List[Dict[str, Any]], dtypes: Dict[str, str], context: str) -> Dict[str, Any]:
        system = (
            "Você é um especialista em dados de mídia do Brasil. "
            "Recebe colunas, dtypes e amostras de um arquivo e deve retornar APENAS JSON válido "
            "com tipo_arquivo, confianca, colunas_mapeadas e estrutura_identificada."
        )

        user = (
            f"COLUNAS: {json.dumps(columns, ensure_ascii=False)}\n"
            f"DTYPES: {json.dumps(dtypes, ensure_ascii=False)}\n"
            f"AMOSTRA: {json.dumps(sample, ensure_ascii=False)[:3000]}\n"
            f"CONTEXTO: {context or ''}\n"
            "Retorne somente JSON válido (sem markdown)."
        )

        payload = {
            "contents": [
                {"role": "user", "parts": [{"text": system + "\n\n" + user}]}
            ]
        }
        params = {"key": self.api_key}
        resp = requests.post(GEMINI_URL, params=params, json=payload, timeout=self.timeout)
        if resp.status_code != 200:
            raise RuntimeError(f"Gemini API error: {resp.status_code} - {resp.text}")
        data = resp.json()
        text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
        )
        content = text.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.endswith("```"):
            content = content[:-3]
        return json.loads(content)

