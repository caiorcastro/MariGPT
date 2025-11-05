from __future__ import annotations

from typing import Dict, List
from urllib.parse import urlparse
import os


class SourceTracker:
    """
    Consolida e apresenta fontes do relatório.
    - Principais: documentos enviados (IBOPE/Kantar, Planos, Analytics)
    - Contexto: links citados pelo Perplexity
    """

    def __init__(self) -> None:
        self.primary_docs: List[str] = []
        self.external_links: List[str] = []

    def add_primary(self, path: str) -> None:
        if path and path not in self.primary_docs:
            self.primary_docs.append(path)

    def add_external_links(self, links: List[str]) -> None:
        for l in links or []:
            if l and l not in self.external_links:
                self.external_links.append(l)

    def render_sources(self) -> str:
        lines: List[str] = []
        lines.append("# Fontes")
        lines.append("Principais (documentos enviados):")
        for p in self.primary_docs:
            lines.append(f"- Arquivo: {os.path.basename(p)}")
        lines.append("")
        if self.external_links:
            lines.append("Contexto (Perplexity):")
            for l in self.external_links:
                host = urlparse(l).netloc
                lines.append(f"- {host} — {l}")
        return "\n".join(lines)

