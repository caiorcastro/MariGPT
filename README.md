# 📚 DOCUMENTAÇÃO COMPLETA - SISTEMA DE GERAÇÃO DE RELATÓRIOS DE MÍDIA COM IA

## 🎯 Visão Geral

Este é um sistema completo de geração automática de relatórios de análise de mídia (TV + Digital) usando Inteligência Artificial.

**O problema:** Agências de mídia recebem arquivos em formatos diferentes e precisam gerar relatórios executivos manualmente.

**A solução:** Sistema IA que entende qualquer formato de arquivo, analisa correlações complexas, enriquece com dados externos e gera apresentações profissionais automaticamente via Gamma App.

---

## 📖 Estrutura da Documentação

Esta documentação está dividida em **3 partes**:

### [**PARTE 1: FUNDAMENTOS E ANÁLISE** →](./INSTRUCOES_PROJETO_RELATORIOS_MIDIA_IA.md)

**Conteúdo:**
- 1. Visão Geral do Projeto
- 2. Objetivos e Propósito
- 3. Arquitetura do Sistema
- 4. Stack Técnica Completa
- 5. Fluxo de Processamento Detalhado
- 6. Componentes do Sistema
- 7.1 Código: Analyzer (Análise Inteligente de Arquivos)
- 7.1 Código: RAG System (Vetorização)

**Leia primeiro se você quer:**
- Entender o problema e a solução
- Ver a arquitetura completa
- Entender como funciona a análise inteligente de arquivos
- Saber como o sistema vetoriza dados tabulares

---

### [**PARTE 2: AGENTE E PIPELINE** →](./INSTRUCOES_PARTE_2_AGENT_PIPELINE.md)

**Conteúdo:**
- 7.2 Código: Agent (Agente LangChain com Ferramentas)
- 7.2 Código: Gamma Client (API Gamma App)
- 7.2 Código: Pipeline (Orquestração Completa)
- 7.3 Utilitários

**Leia se você quer:**
- Entender como o agente raciocina sobre dados
- Ver integração com Gamma API
- Entender o pipeline end-to-end
- Saber como tudo se conecta

---

### [**PARTE 3: FRONTEND, N8N E DEPLOY** →](./INSTRUCOES_PARTE_3_FRONTEND_N8N_DEPLOY.md)

**Conteúdo:**
- 8. Integração N8N (Workflows)
- 9. Frontend React/Next.js
- 10. Deployment e Infraestrutura
- 11. Casos de Uso e Exemplos
- 12. Troubleshooting
- 13. Roadmap Futuro

**Leia se você quer:**
- Implementar o frontend
- Configurar workflows N8N
- Fazer deploy do sistema
- Ver exemplos práticos de uso
- Resolver problemas comuns

---

## 🚀 Quick Start

### Pré-requisitos

```bash
# Software necessário
- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Docker & Docker Compose (opcional)
- Git
```

### APIs Necessárias

1. **OpenAI API** - Para GPT-4 (análise)
2. **Gamma App API** - Para gerar apresentações
3. **Serper API** - Para busca web (opcional)

### Instalação Rápida

```bash
# 1. Clone o repositório
git clone <seu-repo>
cd media-report-ai

# 2. Configure o backend
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. Configure variáveis de ambiente
cp .env.example .env
# Edite .env e adicione suas API keys

# 4. Configure o frontend
cd ../frontend
npm install
cp .env.example .env.local
# Edite .env.local

# 5. Execute (desenvolvimento)
# Terminal 1 - Backend
cd backend
python -m uvicorn src.api:app --reload

# Terminal 2 - Frontend
cd frontend
npm run dev

# 6. Acesse
# Frontend: http://localhost:3000
# Backend: http://localhost:8000
```

### Deploy com Docker

```bash
# 1. Configure .env
cp .env.example .env
# Edite .env com suas configurações

# 2. Execute
docker-compose up -d

# 3. Acesse
# N8N: http://localhost:5678
# Backend: http://localhost:8000
```

---

## 📊 Fluxo Simplificado

```
1. Usuário → Upload arquivos + Briefing
                ↓
2. Sistema → Analisa arquivos com IA (identifica tipo)
                ↓
3. Sistema → Normaliza para formato padrão
                ↓
4. Sistema → Vetoriza dados (RAG)
                ↓
5. Sistema → Agente analisa e busca contexto
                ↓
6. Sistema → Gera narrativa estruturada
                ↓
7. Gamma → Cria apresentação profissional
                ↓
8. Usuário → Recebe link + PDF + Chat para ajustes
```

---

## 🎨 Arquitetura Visual

```
┌─────────────────────────────────────────────────────────┐
│                 FRONTEND (Next.js)                       │
│  • Upload de arquivos                                    │
│  • Formulário de briefing                                │
│  • Chat para ajustes                                     │
└────────────────────┬────────────────────────────────────┘
                     │ HTTPS
                     ▼
┌─────────────────────────────────────────────────────────┐
│              N8N - ORQUESTRAÇÃO                          │
│  • Recebe requisições                                    │
│  • Gerencia estado                                       │
│  • Trigger Python scripts                                │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│           BACKEND PYTHON - CORE                          │
│                                                          │
│  ┌────────────────────────────────────────┐            │
│  │  1. ANALYZER                           │            │
│  │  • Analisa arquivos com GPT-4          │            │
│  │  • Infere estrutura                    │            │
│  │  • Normaliza dados                     │            │
│  └────────────────────────────────────────┘            │
│                     ↓                                    │
│  ┌────────────────────────────────────────┐            │
│  │  2. RAG SYSTEM                         │            │
│  │  • Vetoriza dados (ChromaDB)           │            │
│  │  • Busca semântica                     │            │
│  └────────────────────────────────────────┘            │
│                     ↓                                    │
│  ┌────────────────────────────────────────┐            │
│  │  3. AGENT                              │            │
│  │  • LangChain Agent                     │            │
│  │  • Tools (busca dados, web, calcula)   │            │
│  │  • Raciocina sobre correlações         │            │
│  └────────────────────────────────────────┘            │
│                     ↓                                    │
│  ┌────────────────────────────────────────┐            │
│  │  4. GAMMA CLIENT                       │            │
│  │  • Gera apresentação via API           │            │
│  │  • Polling até conclusão               │            │
│  └────────────────────────────────────────┘            │
└─────────────────────────────────────────────────────────┘
```

---

## 🔑 Conceitos-Chave

### 1. **Análise Inteligente de Arquivos**

O sistema usa GPT-4 para **inferir** a estrutura de arquivos sem schema fixo:

```python
# Input: Excel desconhecido
Colunas: ["Data_Exibicao", "Nome_Prog", "Rtg"]

# GPT-4 analisa e retorna:
{
  "tipo_arquivo": "ibope",
  "colunas_mapeadas": {
    "Data_Exibicao": {
      "significado": "data de exibição do programa",
      "tipo": "data"
    },
    "Rtg": {
      "significado": "rating (audiência)",
      "tipo": "numero"
    }
  }
}

# Sistema normaliza automaticamente
```

### 2. **RAG sobre Dados Tabulares**

Dados são transformados em texto e vetorizados para busca semântica:

```python
# Dados vetorizados:
"Programa: JORNAL NACIONAL
 Rating médio: 24.3 pontos
 Período: Janeiro 2025"

# Agente pode perguntar:
"qual foi a audiência do jornal?"
→ Vector search retorna contexto relevante
```

### 3. **Agente com Ferramentas**

Agente LangChain com 3 ferramentas principais:

1. **buscar_dados_indexados** - Busca nos arquivos
2. **buscar_eventos_externos** - Busca na web
3. **calcular_correlacao** - Analisa TV→Web

### 4. **Gamma API**

Gera apresentações profissionais a partir de texto estruturado:

```markdown
# Slide 1
Conteúdo...

---

# Slide 2
Conteúdo...
```

→ Gamma transforma em apresentação visual

---

## 📁 Estrutura de Arquivos

```
media-report-ai/
│
├── 📄 README.md                                  ← VOCÊ ESTÁ AQUI
├── 📄 INSTRUCOES_PROJETO_RELATORIOS_MIDIA_IA.md ← Parte 1
├── 📄 INSTRUCOES_PARTE_2_AGENT_PIPELINE.md      ← Parte 2
├── 📄 INSTRUCOES_PARTE_3_FRONTEND_N8N_DEPLOY.md ← Parte 3
│
├── backend/
│   ├── src/
│   │   ├── analyzer.py           # Análise inteligente
│   │   ├── rag_system.py         # RAG/Vetorização
│   │   ├── agent.py              # Agente LangChain
│   │   ├── gamma_client.py       # Cliente Gamma
│   │   ├── pipeline.py           # Pipeline completo
│   │   └── utils/
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   └── lib/
│   ├── package.json
│   └── .env.example
│
├── n8n/
│   └── workflows/
│       ├── main-report-generation.json
│       └── chat-adjustment.json
│
├── docker-compose.yml
└── setup.sh
```

---

## 🎯 Casos de Uso

### Caso 1: Análise de Impacto de TV no Site

**Input:**
- IBOPE (audiência)
- Plano de Mídia (inserções)
- Google Analytics (tráfego)
- Briefing: "Medir impacto da novela no site"

**Output:**
- Apresentação com correlação TV→Web
- Uplift de tráfego calculado
- ROI digital
- Recomendações estratégicas

### Caso 2: Análise de Futebol

**Input:**
- IBOPE de jogos
- Google Analytics
- Briefing: "Impacto de jogos do Brasil"

**Sistema busca:**
- Datas dos jogos (web search)
- Adversários
- Contexto (competição)

**Output:**
- Análise de cada jogo
- Picos de engajamento
- Melhor horário para conteúdo

---

## 🔧 Tecnologias Principais

| Categoria | Tecnologia | Uso |
|-----------|------------|-----|
| **Backend** | Python 3.11 | Core do sistema |
| **LLM Framework** | LangChain | Orquestração de IA |
| **LLM** | GPT-4 | Análise e geração |
| **Vector DB** | ChromaDB | Embeddings |
| **Database** | PostgreSQL | Dados estruturados |
| **Orquestração** | N8N | Workflows |
| **Frontend** | Next.js 14 | Interface web |
| **API Apresentação** | Gamma App | Geração de slides |
| **Web Search** | Serper API | Contexto externo |
| **Deploy** | Docker Compose | Containerização |

---

## 📞 Suporte e Contato

### Problemas Comuns

Veja seção de **Troubleshooting** na [Parte 3](./INSTRUCOES_PARTE_3_FRONTEND_N8N_DEPLOY.md#12-troubleshooting)

### Contribuindo

1. Fork o repositório
2. Crie sua feature branch
3. Commit suas mudanças
4. Push para a branch
5. Abra um Pull Request

---

## 📄 Licença

[Adicionar licença apropriada]

---

## 🎓 Próximos Passos

1. **Leia a documentação completa** (3 partes)
2. **Configure o ambiente** (backend + frontend)
3. **Obtenha API keys** (OpenAI, Gamma, Serper)
4. **Teste com dados de exemplo**
5. **Deploy em produção**

---

## ⭐ Recursos Adicionais

- [Documentação LangChain](https://python.langchain.com/docs/get_started/introduction)
- [Gamma App API Docs](https://developers.gamma.app/docs/getting-started)
- [OpenAI API Docs](https://platform.openai.com/docs/introduction)
- [N8N Documentation](https://docs.n8n.io/)

---

**Criado por:** Artplan / Caio
**Última atualização:** Novembro 2025
**Versão:** 1.0

---

## 🚨 IMPORTANTE

Este sistema lida com dados sensíveis de clientes. Certifique-se de:

- ✅ Usar HTTPS em produção
- ✅ Implementar autenticação adequada
- ✅ Criptografar dados sensíveis
- ✅ Seguir LGPD/GDPR
- ✅ Fazer backup regular dos dados
- ✅ Monitorar custos de API
- ✅ Implementar rate limiting

---

**📖 LEIA A DOCUMENTAÇÃO COMPLETA:**

1. [PARTE 1: Fundamentos e Análise](./INSTRUCOES_PROJETO_RELATORIOS_MIDIA_IA.md)
2. [PARTE 2: Agente e Pipeline](./INSTRUCOES_PARTE_2_AGENT_PIPELINE.md)
3. [PARTE 3: Frontend, N8N e Deploy](./INSTRUCOES_PARTE_3_FRONTEND_N8N_DEPLOY.md)

**BOA SORTE! 🚀**
