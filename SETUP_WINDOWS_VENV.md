# Setup Rápido (Windows) – venv + Pipeline

1) Criar e ativar venv

```
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2) Instalar dependências mínimas para smoke test

```
python -m pip install -r backend\requirements-min.txt
```

3) Definir variáveis (opcional)

```
# Perplexity (para pesquisa com citações)
setx PPLX_API_KEY "sk-..."
# Gemini (para análise de colunas via LLM)
setx GEMINI_API_KEY "..."
```

4) Rodar pipeline pelo CLI (sem arquivos)

```
cd backend
python -m src.pipeline_cli "{\"briefing\":{\"cliente\":\"Marca X\",\"objetivo\":\"Teste CLI\",\"periodo\":\"2025-01\"},\"file_paths\":[]}"
```

5) Snapshot JSON

Ao rodar, a pipeline gera `outputs/report_snapshot.json` contendo briefing, schemas inferidos, sample dos dados, contexto RAG, resultado e prompt enviado à Perplexity.

6) GitHub (remoto)

```
git init
git add -A
git commit -m "chore: scaffold"

# Recomendado: GitHub CLI
gh auth login
gh repo create MaryGPT --private --source . --remote origin --push

# Alternativa manual
git remote add origin https://github.com/<seu-usuario>/MaryGPT.git
git push -u origin main
```

