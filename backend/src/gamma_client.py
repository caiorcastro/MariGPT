"""
Cliente Gamma API (stub inicial).

Estrutura de interface compatível com documentação: cria uma geração a partir
de texto já estruturado com '---' separando slides. Implementação real dependerá
das rotas e payloads oficiais; aqui deixamos um stub que valida chave e prepara
payload.
"""

from __future__ import annotations

import os
from typing import Any, Dict

import requests


class GammaClient:
    def __init__(self, api_key: str | None = None, base_url: str | None = None, timeout: int = 60) -> None:
        self.api_key = api_key or os.getenv("GAMMA_API_KEY")
        if not self.api_key:
            raise RuntimeError("GAMMA_API_KEY não configurada")
        self.base_url = base_url or os.getenv("GAMMA_API_BASE", "https://api.gamma.app")
        self.timeout = timeout

    def create_presentation(self, narrative_text: str, export_as: str = "pdf") -> Dict[str, Any]:
        # Atenção: endpoints podem diferir; ajustar conforme docs oficiais.
        url = f"{self.base_url}/v1/generations"
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {
            "inputText": narrative_text,
            "textMode": "paste",
            "format": "presentation",
            "cardSplit": "inputTextBreaks",
            "textOptions": {"language": "pt-br", "tone": "professional, data-driven"},
            "exportAs": export_as,
        }
        resp = requests.post(url, json=payload, headers=headers, timeout=self.timeout)
        if resp.status_code not in (200, 201, 202):
            raise RuntimeError(f"Gamma API error: {resp.status_code} - {resp.text}")
        return resp.json()

