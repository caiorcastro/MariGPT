# Integração Perplexity – Relatório de Pesquisa com Citações

Esta camada adiciona pesquisa na web usando a Perplexity API para complementar o briefing e os documentos enviados, sempre com links de fontes confiáveis.

- API: https://api.perplexity.ai/chat/completions
- Variáveis de ambiente: `PPLX_API_KEY` (obrigatória), `PPLX_MODEL` (opcional, padrão `pplx-70b-online`)

## Como funciona

1. A pipeline analisa e normaliza os arquivos (IBOPE/Plano/Analytics) e gera um contexto (RAG) textual.
2. Construímos um prompt com base no briefing + contexto RAG.
3. Chamamos a Perplexity e coletamos o resumo e as citações (links) retornados.
4. O relatório final inclui uma seção “Fontes” separando:
   - Principais (documentos enviados)
   - Contexto (Perplexity) – links clicáveis

Regra de ouro: números sempre vêm dos documentos enviados (ex.: IBOPE/Kantar). A Perplexity serve para contexto textual, eventos e tendências.

## Configuração

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# Edite .env e defina PPLX_API_KEY=sk-...
```

## Uso rápido (sem frontend)

```bash
python - << 'PY'
from src.pipeline import MediaReportPipeline

briefing = {
  "cliente": "Marca X",
  "objetivo": "Analisar impacto da novela no site",
  "periodo": "01/01/2025-31/01/2025",
  "programas": ["Novela das 9", "Jornal Nacional"],
}
# Substitua pelos seus arquivos locais
files = []  # ["/caminho/ibope.xlsx", "/caminho/ga.csv"]

pipeline = MediaReportPipeline()
res = pipeline.process_full_report(briefing, files)
print(res["narrative"])  # Inclui seção 'Fontes'
PY
```

## Endpoint e formato

- URL: `POST https://api.perplexity.ai/chat/completions`
- Payload mínimo:

```json
{
  "model": "pplx-70b-online",
  "messages": [
    {"role": "system", "content": "Você é um pesquisador ..."},
    {"role": "user", "content": "<prompt baseado no briefing>"}
  ],
  "temperature": 0.1
}
```

- Resposta: usamos `choices[0].message.content` e, quando presente, `citations` (em alguns modelos, vem em `message.citations`).

## Preferência por fontes

- Números, KPIs e métricas: sempre vindos dos arquivos enviados (IBOPE/Kantar, Plano, Analytics). Mandatório.
- Contexto, definições e eventos: Perplexity, com links.
- Caso um número não esteja nos documentos, a saída deve indicar explicitamente a ausência (sem alucinação).

## Próximos passos

- Substituir RAG léxico por ChromaDB com embeddings.
- Adicionar validação automática de reputação das fontes (domínios whitelisted).
- Parametrizar escopo de pesquisa (período/gl/hl pt-br) por briefing.
