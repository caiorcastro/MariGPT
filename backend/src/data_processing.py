from __future__ import annotations

from typing import Any, Dict, List, Optional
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

