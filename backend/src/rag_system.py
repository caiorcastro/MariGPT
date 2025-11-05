"""
RAG simples para contexto textual de dados tabulares.
Implementação inicial sem vetorização pesada; usa matching lexical e ranking básico.

Interface compatível para futura troca por ChromaDB.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import math
import re


@dataclass
class RagDoc:
    content: str
    metadata: Dict[str, Any]


class DataRAGSystem:
    def __init__(self) -> None:
        # session_id -> list[RagDoc]
        self._store: Dict[str, List[RagDoc]] = {}

    def reset_session(self, session_id: str) -> None:
        self._store[session_id] = []

    def index_analyzed_files(self, normalized_files: List[Dict[str, Any]], session_id: str) -> int:
        docs: List[RagDoc] = self._store.setdefault(session_id, [])
        for item in normalized_files:
            tipo = item.get("tipo")
            df = item.get("data")
            if df is None:
                continue
            try:
                if tipo == "ibope":
                    content = self._ibope_to_text(df)
                elif tipo == "midia":
                    content = self._midia_to_text(df)
                elif tipo == "analytics":
                    content = self._analytics_to_text(df)
                else:
                    content = df.head(50).to_string(index=False)
            except Exception:
                content = str(df.head(20))

            docs.append(RagDoc(content=content, metadata={"tipo": tipo}))
        return len(docs)

    def get_relevant_context(self, question: str, session_id: str, k: int = 3) -> str:
        docs = self._store.get(session_id, [])
        if not docs:
            return ""
        ranking = sorted(docs, key=lambda d: self._score(question, d.content), reverse=True)
        top = ranking[:k]
        joined = []
        for i, d in enumerate(top, 1):
            joined.append(f"[Doc {i} | tipo={d.metadata.get('tipo')}]\n{d.content}")
        return "\n\n".join(joined)

    # --- Helpers
    def _score(self, q: str, doc: str) -> float:
        q_tokens = self._tokens(q)
        d_tokens = self._tokens(doc)
        inter = len(q_tokens & d_tokens)
        return inter / (1 + math.log(1 + len(d_tokens)))

    def _tokens(self, text: str) -> set:
        # Python re não suporta \p{L}; usar \w com UNICODE é suficiente aqui
        return set(re.findall(r"\w+", text.lower(), flags=re.UNICODE)) if text else set()

    def _ibope_to_text(self, df) -> str:
        lines = ["Tipo: IBOPE (audiência de TV)"]
        if "programa" in df.columns:
            lines.append(f"Programas únicos: {df['programa'].nunique()}")
        if "rating" in df.columns:
            lines.append(f"Rating médio: {round(float(df['rating'].mean()), 2)}")
            lines.append(f"Rating máximo: {round(float(df['rating'].max()), 2)}")
        lines.append("Amostra:")
        lines.append(df.head(10).to_string(index=False))
        return "\n".join(lines)

    def _midia_to_text(self, df) -> str:
        lines = ["Tipo: PLANO DE MÍDIA (inserções)"]
        if "insercoes" in df.columns:
            lines.append(f"Total de inserções: {int(df['insercoes'].fillna(0).sum())}")
        if "custo" in df.columns:
            lines.append(f"Investimento total: {round(float(df['custo'].fillna(0).sum()), 2)}")
        lines.append("Amostra:")
        lines.append(df.head(10).to_string(index=False))
        return "\n".join(lines)

    def _analytics_to_text(self, df) -> str:
        lines = ["Tipo: GOOGLE ANALYTICS (tráfego)"]
        if "sessoes" in df.columns:
            lines.append(f"Sessões totais: {int(df['sessoes'].fillna(0).sum())}")
        if "usuarios" in df.columns:
            lines.append(f"Usuários totais: {int(df['usuarios'].fillna(0).sum())}")
        lines.append("Amostra:")
        lines.append(df.head(10).to_string(index=False))
        return "\n".join(lines)
