# Integração Gamma (Apresentações)

A M.A.R.I. gera narrativa estruturada (com `---` separando slides) e a envia à Gamma API para criar uma apresentação (PDF/PPTX).

- Base URL: `https://api.gamma.app` (ajuste via `GAMMA_API_BASE`)
- Chave: `GAMMA_API_KEY`

## Variáveis de Ambiente

```
GAMMA_API_KEY=sk-gamma-...
GAMMA_API_BASE=https://api.gamma.app  # opcional
```

## Cliente

Arquivo: `backend/src/gamma_client.py`

- `create_presentation(narrative_text, export_as='pdf')` → retorna JSON da geração (stub compatível; ajuste endpoints conforme docs oficiais que você enviar).

## Fluxo sugerido

1. Pipeline gera `narrative` com seções separadas por `---`.
2. Chamamos `GammaClient.create_presentation(narrative)`.
3. Polling do status da geração (implementar quando a doc oficial estiver disponível).
4. Exibir `gammaUrl`/links para download.

## Exemplo rápido

```
from src.gamma_client import GammaClient

client = GammaClient()
res = client.create_presentation(narrative_text)
print(res)
```

## Próximos passos
- Implementar polling conforme rota oficial (`/generations/{id}` ou equivalente).
- Opções de tom, idioma, imagens e split de cards.
- Exportar PDF/PPTX
automático após conclusão.
