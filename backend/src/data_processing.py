from __future__ import annotations

from typing import Any, Dict, List, Optional, Iterable
import pandas as pd


def compute_core_metrics(normalized: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Consolida métricas principais por tipo.
    Regra: números são sempre derivados dos documentos (ex.: IBOPE) e não da web.
    """
    out: Dict[str, Any] = {"ibope": {}, "midia": {}, "analytics": {}, "google_ads": {}}

    for item in normalized:
        tipo = item.get("tipo")
        df: Optional[pd.DataFrame] = item.get("data")
        if df is None or df.empty:
            continue

        if tipo == "ibope":
            out["ibope"]["rating_medio"] = _safe_mean(df, "rating")
            out["ibope"]["rating_max"] = _safe_max(df, "rating")
            out["ibope"]["programas_unicos"] = int(df["programa"].nunique()) if "programa" in df.columns else None
        elif tipo == "midia":
            out["midia"]["insercoes_total"] = _safe_sum(df, "insercoes")
            out["midia"]["investimento_total"] = _safe_sum(df, "custo")
        elif tipo == "analytics":
            out["analytics"]["sessoes_total"] = _safe_sum(df, "sessoes")
            out["analytics"]["usuarios_total"] = _safe_sum(df, "usuarios")
        elif tipo == "google_ads":
            out["google_ads"]["impressoes"] = _safe_sum(df, "impressoes")
            out["google_ads"]["cliques"] = _safe_sum(df, "cliques")
            out["google_ads"]["custo"] = _safe_sum(df, "custo")
            out["google_ads"]["conversoes"] = _safe_sum(df, "conversoes")

    # Calcular subíndices simples (ex.: CPM)
    if out["midia"].get("investimento_total") and out["google_ads"].get("impressoes"):
        imp = out["google_ads"]["impressoes"]
        custo = out["midia"]["investimento_total"]
        if imp and imp > 0:
            out["midia"]["cpm"] = (custo / imp) * 1000.0

    return out


def compute_ga_breakdown(df: pd.DataFrame, brand_terms: Iterable[str] | None = None) -> Dict[str, Any]:
    """
    Consolida sessões por categorias: direto, orgânico, pesquisa institucional (marca), outros.
    Heurísticas:
      - direto: source == '(direct)' ou medium em ('(none)', 'direct')
      - orgânico: medium == 'organic' ou source in ['google','bing','yahoo'] e medium contém 'organic'
      - pesquisa institucional: derivada de 'campaign'/'utm_campaign'/'keyword' contendo termos de marca
    """
    if df is None or df.empty:
        return {}

    # Normalizar possíveis colunas GA
    cols = {c.lower(): c for c in df.columns}
    source_col = cols.get("source") or cols.get("origem") or cols.get("source/medium")
    medium_col = cols.get("medium") or cols.get("midia")
    campaign_col = cols.get("campaign") or cols.get("utm_campaign")
    keyword_col = cols.get("keyword")
    sessions_col = cols.get("sessoes") or cols.get("sessions")

    if not sessions_col:
        return {}

    brand_terms = [t.strip().lower() for t in (brand_terms or []) if t and len(t) > 1]

    def is_direct(row) -> bool:
        s = str(row.get(source_col, "")).lower() if source_col else ""
        m = str(row.get(medium_col, "")).lower() if medium_col else ""
        return s == "(direct)" or m in ("(none)", "direct")

    def is_organic(row) -> bool:
        s = str(row.get(source_col, "")).lower() if source_col else ""
        m = str(row.get(medium_col, "")).lower() if medium_col else ""
        return (m == "organic") or (s in ("google", "bing", "yahoo") and "organic" in m)

    def is_brand_search(row) -> bool:
        text = " ".join(
            str(row.get(c, ""))
            for c in [campaign_col, keyword_col]
            if c is not None
        ).lower()
        return any(bt in text for bt in brand_terms) if brand_terms else False

    df = df.copy()
    df["_direct"] = df.apply(is_direct, axis=1)
    df["_organic"] = df.apply(is_organic, axis=1)
    df["_brand"] = df.apply(is_brand_search, axis=1)

    total = float(df[sessions_col].fillna(0).sum())
    buckets = {
        "direto": float(df.loc[df["_direct"], sessions_col].fillna(0).sum()),
        "organico": float(df.loc[df["_organic"], sessions_col].fillna(0).sum()),
        "pesquisa_institucional": float(df.loc[df["_brand"], sessions_col].fillna(0).sum()),
    }
    buckets["outros"] = max(0.0, total - sum(buckets.values()))

    return {"total_sessoes": total, "por_categoria": buckets}


def compute_tv_web_uplift(tv_df: pd.DataFrame, web_df: pd.DataFrame, window_min: int = 30) -> Optional[float]:
    """
    Uplift aproximado entre eventos de TV e sessões web em janela pós-evento.
    Supõe presença de colunas 'data' (datetime) e 'rating' (TV) / 'sessoes' (web).
    Retorna percentual de uplift estimado.
    """
    if tv_df is None or web_df is None:
        return None
    if "data" not in tv_df.columns or "data" not in web_df.columns:
        return None
    if "rating" not in tv_df.columns or "sessoes" not in web_df.columns:
        return None

    # Baseline web (média geral)
    baseline = web_df["sessoes"].dropna().mean()
    if not baseline or baseline <= 0:
        return None

    # Proxy: quando rating do dia acima da média, assume pico no web nesse dia
    tv_daily = tv_df.copy()
    tv_daily["dia"] = tv_daily["data"].dt.date
    web_daily = web_df.copy()
    web_daily["dia"] = web_daily["data"].dt.date

    tv_agg = tv_daily.groupby("dia")["rating"].mean()
    web_agg = web_daily.groupby("dia")["sessoes"].mean()

    joined = (
        pd.concat([tv_agg, web_agg], axis=1, keys=["rating", "sessoes"]).dropna()
    )
    if joined.empty:
        return None

    # Estimar uplift como média de (sessoes/baseline - 1) em dias com rating > média
    tv_mean = joined["rating"].mean()
    high_tv = joined[joined["rating"] > tv_mean]
    if high_tv.empty:
        return None
    uplift = (high_tv["sessoes"] / baseline - 1.0).mean()
    return float(uplift)


def _safe_sum(df: pd.DataFrame, col: str) -> Optional[float]:
    if col in df.columns:
        return float(df[col].fillna(0).sum())
    return None


def _safe_mean(df: pd.DataFrame, col: str) -> Optional[float]:
    if col in df.columns:
        s = df[col].dropna()
        return float(s.mean()) if not s.empty else None
    return None


def _safe_max(df: pd.DataFrame, col: str) -> Optional[float]:
    if col in df.columns:
        s = df[col].dropna()
        return float(s.max()) if not s.empty else None
    return None
