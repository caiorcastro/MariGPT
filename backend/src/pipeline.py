from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from .analyzer import IntelligentFileAnalyzer
from .rag_system import DataRAGSystem
from .perplexity_client import PerplexityClient
from .source_tracker import SourceTracker
from .data_processing import compute_core_metrics, compute_tv_web_uplift


class MediaReportPipeline:
    """
    Pipeline principal de geração de relatório.
    - Analisa e normaliza arquivos
    - Indexa contexto no RAG
    - Faz pesquisa no Perplexity com base no briefing e nos docs
    - Consolida narrativa com fontes explícitas
    """

    def __init__(self, use_llm_analyzer: bool = False):
        self.analyzer = IntelligentFileAnalyzer(use_llm=use_llm_analyzer)
        self.rag = DataRAGSystem()
        self.source_tracker = SourceTracker()

        self._perplexity_available = bool(os.getenv("PPLX_API_KEY"))
        self._perplexity_client = None
        if self._perplexity_available:
            try:
                self._perplexity_client = PerplexityClient()
            except Exception:
                self._perplexity_available = False

    def process_full_report(
        self, briefing: Dict[str, Any], uploaded_files: List[str], user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        session_id = user_id or "session"

        analyzed: List[Dict[str, Any]] = []
        normalized: List[Dict[str, Any]] = []

        # 1) Analisar e normalizar arquivos
        for f in uploaded_files:
            analyzed_file = self.analyzer.analyze_file(f, file_context=str(briefing))
            norm = self.analyzer.normalize_to_standard_format(analyzed_file)
            analyzed.append({"file": f, "schema": analyzed_file.schema})
            normalized.append(norm)
            self.source_tracker.add_primary(f)

        # 2) Indexar no RAG
        self.rag.reset_session(session_id)
        self.rag.index_analyzed_files(normalized, session_id)

        # 3) Consolidação de métricas (números sempre dos documentos)
        metrics = compute_core_metrics(normalized)
        tv_df = next((n["data"] for n in normalized if n.get("tipo") == "ibope"), None)
        web_df = next((n["data"] for n in normalized if n.get("tipo") == "analytics"), None)
        uplift = None
        try:
            if tv_df is not None and web_df is not None:
                uplift = compute_tv_web_uplift(tv_df, web_df)
        except Exception:
            uplift = None

        # 4) Gerar contexto (RAG) para a pesquisa
        rag_context = self.rag.get_relevant_context(
            question=(briefing.get("objetivo") or "dados e insights"), session_id=session_id, k=3
        )

        # 5) Pesquisa Perplexity
        research = None
        if self._perplexity_available and self._perplexity_client:
            try:
                research = self._perplexity_client.generate_research(briefing=briefing, docs_context=rag_context)
                self.source_tracker.add_external_links(research.get("citations") or [])
            except Exception as e:
                research = {"error": str(e)}

        # 6) Montar narrativa (slides separados por ---)
        narrative = self._build_narrative(briefing, metrics, uplift, research)

        # 7) Saída
        return {
            "success": True,
            "narrative": narrative,
            "metrics": metrics,
            "uplift": uplift,
            "perplexity": {k: v for k, v in (research or {}).items() if k != "raw_response"},
        }

    # --- Internals
    def _build_narrative(
        self, briefing: Dict[str, Any], metrics: Dict[str, Any], uplift: Optional[float], research: Optional[Dict[str, Any]]
    ) -> str:
        cliente = briefing.get("cliente", "Cliente")
        objetivo = briefing.get("objetivo", "Objetivo não especificado")
        periodo = briefing.get("periodo", "Período não especificado")

        # Slide 1: Contexto da Campanha
        parts: List[str] = []
        parts.append("# Contexto da Campanha")
        parts.append(f"Cliente: {cliente}")
        parts.append(f"Objetivo: {objetivo}")
        parts.append(f"Período: {periodo}")
        parts.append("")
        parts.append("---")

        # Slide 2: Números-Chave (dos documentos)
        parts.append("# Números-Chave (documentos enviados)")
        ib = metrics.get("ibope", {})
        md = metrics.get("midia", {})
        ga = metrics.get("analytics", {})
        if ib:
            if ib.get("rating_medio") is not None:
                parts.append(f"Rating médio TV: {round(ib['rating_medio'], 2)}")
            if ib.get("rating_max") is not None:
                parts.append(f"Maior rating: {round(ib['rating_max'], 2)}")
        if md:
            if md.get("insercoes_total") is not None:
                parts.append(f"Inserções de mídia: {int(md['insercoes_total'])}")
            if md.get("investimento_total") is not None:
                parts.append(f"Investimento total (R$): {round(md['investimento_total'], 2)}")
            if md.get("cpm") is not None:
                parts.append(f"CPM estimado (R$): {round(md['cpm'], 2)}")
        if ga:
            if ga.get("sessoes_total") is not None:
                parts.append(f"Sessões (GA): {int(ga['sessoes_total'])}")
            if ga.get("usuarios_total") is not None:
                parts.append(f"Usuários (GA): {int(ga['usuarios_total'])}")
        if uplift is not None:
            parts.append(f"Uplift médio estimado TV→Web: {round(uplift*100.0, 1)}%")
        parts.append("")
        parts.append("---")

        # Slide 3: Contexto de Mercado (Perplexity)
        parts.append("# Contexto de Mercado (Perplexity)")
        if research and research.get("summary"):
            parts.append(str(research["summary"]).strip())
        else:
            parts.append("Pesquisa web não executada ou sem resultados.")
        parts.append("")
        parts.append("---")

        # Slide 4: Conclusões e Próximos Passos (placeholder)
        parts.append("# Conclusões e Próximos Passos")
        parts.append("- Consolidar presença na janela de maior impacto TV→Web.")
        parts.append("- Ajustar distribuição de inserções conforme performance.")
        parts.append("- Preparar landing pages para capturar picos de tráfego.")
        parts.append("")
        parts.append("---")

        # Slide 5: Fontes (sempre explicadas)
        parts.append(self.source_tracker.render_sources())

        return "\n".join(parts)

