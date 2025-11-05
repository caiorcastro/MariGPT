"""
Analisador Inteligente de Arquivos
 - Lê CSV/XLSX
 - Tenta identificar tipo de arquivo (ibope, midia, analytics, google_ads, outro)
 - Normaliza para um formato mínimo padrão

Notas:
 - Usa heurísticas locais; se OPENAI_API_KEY estiver configurada, tenta enriquecimento via LLM (opcional).
"""

from __future__ import annotations

import os
import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd


SUPPORTED_TYPES = ("ibope", "midia", "analytics", "google_ads", "outro")


@dataclass
class AnalyzedFile:
    schema: Dict[str, Any]
    dataframe: pd.DataFrame
    file_path: str
    file_name: str


class IntelligentFileAnalyzer:
    def __init__(self, use_llm: bool = False, use_gemini: bool = True, llm_model: str = "gpt-4-turbo-preview"):
        self.use_llm = use_llm and bool(os.getenv("OPENAI_API_KEY"))
        self.use_gemini = use_gemini and bool(os.getenv("GEMINI_API_KEY"))
        self.llm_model = llm_model
        self._llm = None

    def analyze_file(self, file_path: str, file_context: Optional[str] = "") -> AnalyzedFile:
        df = self._read_file(file_path)

        columns = list(df.columns)
        sample_data = df.head(10).to_dict("records")
        dtypes = {col: str(dtype) for col, dtype in df.dtypes.items()}

        if self.use_gemini:
            schema = self._analyze_with_gemini(columns, sample_data, dtypes, context=file_context)
        elif self.use_llm:
            schema = self._analyze_with_llm(columns, sample_data, dtypes, context=file_context)
        else:
            schema = self._analyze_with_heuristics(columns, sample_data, dtypes)

        return AnalyzedFile(
            schema=schema,
            dataframe=df,
            file_path=file_path,
            file_name=os.path.basename(file_path),
        )

    def normalize_to_standard_format(self, analyzed_file: AnalyzedFile) -> Dict[str, Any]:
        schema = analyzed_file.schema
        df = analyzed_file.dataframe.copy()
        tipo = schema.get("tipo_arquivo", "outro")

        if tipo == "ibope":
            return self._normalize_ibope(df, schema)
        if tipo == "midia":
            return self._normalize_midia(df, schema)
        if tipo == "analytics":
            return self._normalize_analytics(df, schema)
        if tipo == "google_ads":
            return self._normalize_google_ads(df, schema)
        return self._normalize_generic(df, schema)

    # --- Internals
    def _read_file(self, file_path: str) -> pd.DataFrame:
        ext = os.path.splitext(file_path)[1].lower()
        if ext in (".xlsx", ".xls"):
            return pd.read_excel(file_path)
        if ext == ".csv":
            for enc in ("utf-8", "latin-1", "iso-8859-1"):
                try:
                    return pd.read_csv(file_path, encoding=enc)
                except UnicodeDecodeError:
                    continue
            raise ValueError("Não foi possível ler CSV com encodings comuns")
        raise ValueError(f"Formato de arquivo não suportado: {ext}")

    def _analyze_with_heuristics(
        self, columns: List[str], sample: List[Dict[str, Any]], dtypes: Dict[str, str]
    ) -> Dict[str, Any]:
        low_cols = [c.lower() for c in columns]
        txt = " ".join(low_cols)

        tipo = "outro"
        if any(k in txt for k in ["rtg", "rating", "share", "programa", "emissora"]):
            tipo = "ibope"
        elif any(k in txt for k in ["inser", "veicula", "midia", "custo", "grps", "formato"]):
            tipo = "midia"
        elif any(k in txt for k in ["sessions", "sess", "users", "pageviews", "utm", "source", "medium"]):
            tipo = "analytics"
        elif any(k in txt for k in ["impressions", "clicks", "cost", "conversions", "campaign"]):
            tipo = "google_ads"

        mapped = {}
        for col in columns:
            cl = col.lower()
            if any(w in cl for w in ["data", "date", "dia"]):
                mapped[col] = {"significado": "data", "tipo_dado": "data", "campo_chave": True}
            elif any(w in cl for w in ["hora", "hour", "horario", "time"]):
                mapped[col] = {"significado": "horario", "tipo_dado": "hora", "campo_chave": False}
            elif any(w in cl for w in ["programa", "program", "show"]):
                mapped[col] = {"significado": "programa", "tipo_dado": "texto", "campo_chave": True}
            elif any(w in cl for w in ["rtg", "rating", "audien", "audiencia"]):
                mapped[col] = {"significado": "rating", "tipo_dado": "numero", "campo_chave": True}
            elif "share" in cl:
                mapped[col] = {"significado": "share", "tipo_dado": "numero", "campo_chave": False}
            elif any(w in cl for w in ["sess", "sessions"]):
                mapped[col] = {"significado": "sessoes", "tipo_dado": "numero", "campo_chave": False}
            elif any(w in cl for w in ["usuarios", "users"]):
                mapped[col] = {"significado": "usuarios", "tipo_dado": "numero", "campo_chave": False}
            else:
                mapped[col] = {"significado": col, "tipo_dado": "texto", "campo_chave": False}

        return {
            "tipo_arquivo": tipo,
            "confianca": 0.7,
            "colunas_mapeadas": mapped,
            "estrutura_identificada": {
                "tem_series_temporais": any(v["tipo_dado"] == "data" for v in mapped.values()),
            },
        }

    def _analyze_with_llm(
        self, columns: List[str], sample_data: List[Dict[str, Any]], dtypes: Dict[str, str], context: str
    ) -> Dict[str, Any]:
        # Lazy import to avoid hard dependency at runtime
        from langchain_openai import ChatOpenAI
        from langchain.prompts import ChatPromptTemplate

        llm = ChatOpenAI(model=self.llm_model, temperature=0, api_key=os.getenv("OPENAI_API_KEY"))
        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "Você é um especialista em análise de dados de mídia. Retorne APENAS JSON válido.",
                ),
                (
                    "user",
                    (
                        "Analise as colunas, dtypes e amostra e identifique tipo do arquivo e mapeamento.\n"
                        "COLUNAS: {columns}\nDTYPES: {dtypes}\nAMOSTRA: {sample}\nCONTEXTO: {context}\n"
                        "Retorne JSON com chaves: tipo_arquivo, confianca, colunas_mapeadas, estrutura_identificada."
                    ),
                ),
            ]
        )
        msg = prompt.format_messages(
            columns=json.dumps(columns, ensure_ascii=False),
            dtypes=json.dumps(dtypes, ensure_ascii=False),
            sample=json.dumps(sample_data, ensure_ascii=False)[:3000],
            context=context or "",
        )
        resp = llm.invoke(msg)
        content = resp.content.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.endswith("```"):
            content = content[:-3]
        return json.loads(content)

    def _analyze_with_gemini(
        self, columns: List[str], sample_data: List[Dict[str, Any]], dtypes: Dict[str, str], context: str
    ) -> Dict[str, Any]:
        from .gemini_client import GeminiClient

        client = GeminiClient()
        return client.analyze_schema(columns, sample_data, dtypes, context)

    # --- Normalizers
    def _normalize_ibope(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
        colmap: Dict[str, str] = {}
        for col, info in schema.get("colunas_mapeadas", {}).items():
            s = (info.get("significado") or "").lower()
            if s in ("data", "dia") or "data" in s:
                colmap[col] = "data"
            elif "hor" in s or "time" in s:
                colmap[col] = "horario"
            elif "programa" in s or "show" in s:
                colmap[col] = "programa"
            elif "rating" in s or "audi" in s:
                colmap[col] = "rating"
            elif "share" in s:
                colmap[col] = "share"

        out = df.rename(columns=colmap)
        if "data" in out.columns:
            out["data"] = pd.to_datetime(out["data"], errors="coerce", dayfirst=True)
        for numc in ("rating", "share"):
            if numc in out.columns:
                out[numc] = pd.to_numeric(out[numc], errors="coerce")
        if "programa" in out.columns:
            out["programa"] = out["programa"].astype(str).str.upper().str.strip()
        out = out.dropna(subset=[c for c in ("data", "programa", "rating") if c in out.columns])
        return {"tipo": "ibope", "data": out, "colunas_disponiveis": list(out.columns)}

    def _normalize_midia(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
        # Minimal mapping for media plan
        colmap: Dict[str, str] = {}
        for col, info in schema.get("colunas_mapeadas", {}).items():
            s = (info.get("significado") or "").lower()
            if "data" in s:
                colmap[col] = "data"
            elif any(k in s for k in ("programa", "program", "show")):
                colmap[col] = "programa"
            elif any(k in s for k in ("custo", "invest")):
                colmap[col] = "custo"
            elif any(k in s for k in ("inser", "veicul")):
                colmap[col] = "insercoes"
        out = df.rename(columns=colmap)
        if "data" in out.columns:
            out["data"] = pd.to_datetime(out["data"], errors="coerce", dayfirst=True)
        for numc in ("custo", "insercoes"):
            if numc in out.columns:
                out[numc] = pd.to_numeric(out[numc], errors="coerce")
        return {"tipo": "midia", "data": out, "colunas_disponiveis": list(out.columns)}

    def _normalize_analytics(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
        colmap: Dict[str, str] = {}
        for col, info in schema.get("colunas_mapeadas", {}).items():
            s = (info.get("significado") or "").lower()
            if "data" in s:
                colmap[col] = "data"
            elif any(k in s for k in ("sess", "session")):
                colmap[col] = "sessoes"
            elif any(k in s for k in ("usuarios", "users")):
                colmap[col] = "usuarios"
        out = df.rename(columns=colmap)
        if "data" in out.columns:
            out["data"] = pd.to_datetime(out["data"], errors="coerce", dayfirst=True)
        for numc in ("sessoes", "usuarios"):
            if numc in out.columns:
                out[numc] = pd.to_numeric(out[numc], errors="coerce")
        return {"tipo": "analytics", "data": out, "colunas_disponiveis": list(out.columns)}

    def _normalize_google_ads(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
        colmap: Dict[str, str] = {}
        for col, info in schema.get("colunas_mapeadas", {}).items():
            s = (info.get("significado") or "").lower()
            if "data" in s:
                colmap[col] = "data"
            elif any(k in s for k in ("impressions", "imp", "impressoes")):
                colmap[col] = "impressoes"
            elif any(k in s for k in ("click", "cliques")):
                colmap[col] = "cliques"
            elif any(k in s for k in ("custo", "cost")):
                colmap[col] = "custo"
            elif any(k in s for k in ("convers", "conv")):
                colmap[col] = "conversoes"
        out = df.rename(columns=colmap)
        if "data" in out.columns:
            out["data"] = pd.to_datetime(out["data"], errors="coerce", dayfirst=True)
        for numc in ("impressoes", "cliques", "custo", "conversoes"):
            if numc in out.columns:
                out[numc] = pd.to_numeric(out[numc], errors="coerce")
        return {"tipo": "google_ads", "data": out, "colunas_disponiveis": list(out.columns)}

    def _normalize_generic(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
        return {"tipo": "outro", "data": df, "colunas_disponiveis": list(df.columns)}
