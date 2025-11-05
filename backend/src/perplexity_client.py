"""
Cliente Perplexity API para pesquisa contextual com citações.

Requer variável de ambiente PPLX_API_KEY.
"""

from __future__ import annotations

import os
import json
from typing import Any, Dict, List, Optional

import requests


PPLX_API_URL = "https://api.perplexity.ai/chat/completions"


class PerplexityClient:
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None, timeout: int = 60):
        self.api_key = api_key or os.getenv("PPLX_API_KEY")
        if not self.api_key:
            raise RuntimeError("PPLX_API_KEY não configurada no ambiente")
        self.model = model or os.getenv("PPLX_MODEL", "pplx-70b-online")
        self.timeout = timeout

    def generate_research(
        self,
        briefing: Dict[str, Any],
        docs_context: str,
        locale: str = "pt-BR",
    ) -> Dict[str, Any]:
        system = (
            "Você é um pesquisador de mídia brasileiro."
            " Faça pesquisa na web e retorne um resumo factual, com links de fontes confiáveis."
            " Priorize fontes oficiais, institucionais, veículos jornalísticos de grande reputação."
        )

        user_prompt = self._build_prompt(briefing, docs_context, locale)

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user_prompt},
            ],
            # temperature próxima de 0 para factualidade
            "temperature": 0.1,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        resp = requests.post(PPLX_API_URL, headers=headers, data=json.dumps(payload), timeout=self.timeout)
        if resp.status_code != 200:
            raise RuntimeError(f"Perplexity API error: {resp.status_code} - {resp.text}")
        data = resp.json()

        content = None
        citations: List[str] = []
        try:
            content = data["choices"][0]["message"]["content"]
            # Algumas versões retornam citations em message.citations; em outras no topo
            citations = (
                data["choices"][0]["message"].get("citations")
                or data["choices"][0].get("citations")
                or data.get("citations")
                or []
            )
        except Exception:
            content = str(data)

        # Fallback: extrair URLs do conteúdo se não houver citations
        if not citations and isinstance(content, str):
            citations = self._extract_urls(content)

        return {
            "summary": content,
            "citations": citations,
            "raw_response": data,
            "prompt": user_prompt,
        }

    def _build_prompt(self, briefing: Dict[str, Any], docs_context: str, locale: str) -> str:
        cliente = briefing.get("cliente") or briefing.get("client") or "Cliente"
        objetivo = briefing.get("objetivo") or briefing.get("objective") or "Objetivo não especificado"
        periodo = briefing.get("periodo") or briefing.get("period") or "Período não especificado"
        programas = briefing.get("programas") or briefing.get("programs") or []
        if isinstance(programas, list):
            programas_str = ", ".join(programas)
        else:
            programas_str = str(programas)

        return (
            f"Idioma: {locale}. Responda em português do Brasil.\n"
            f"Briefing:\n- Cliente: {cliente}\n- Objetivo: {objetivo}\n- Período: {periodo}\n- Programas: {programas_str}\n\n"
            "Contexto adicional dos documentos fornecidos (considerar como fonte principal para números;\n"
            "não contradizer os números):\n"
            f"{docs_context[:6000]}\n\n"
            "Tarefa: Faça uma pesquisa focada para apoiar este briefing, trazendo: \n"
            "- Tendências, fatos recentes, eventos relevantes no período.\n"
            "- Comparativos relevantes (quando existirem).\n"
            "- Citações de fontes confiáveis com links.\n"
            "- Não invente números; se um número não estiver nas fontes, indique a ausência.\n"
            "Formato de saída: \n"
            "1) 'Contexto de Mercado' com 3-6 bullets.\n"
            "2) 'Eventos Relevantes no Período'.\n"
            "3) 'Implicações para a Estratégia'.\n"
            "4) 'Fontes' com lista de links (um por linha).\n"
        )

    def _extract_urls(self, text: str) -> List[str]:
        import re

        pattern = r"https?://[^\s)\]]+"
        return list(dict.fromkeys(re.findall(pattern, text or "")))

