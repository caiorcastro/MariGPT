# INSTRUÇÕES PROJETO - PARTE 3: FRONTEND, N8N, DEPLOYMENT

## Continuação das partes 1 e 2

---

## 8. INTEGRAÇÃO N8N

### 8.1 Workflow Principal - Geração de Relatório

```json
{
  "name": "Geração de Relatório de Mídia",
  "nodes": [
    {
      "parameters": {
        "httpMethod": "POST",
        "path": "generate-report",
        "responseMode": "responseNode",
        "options": {}
      },
      "name": "Webhook",
      "type": "n8n-nodes-base.webhook",
      "position": [250, 300]
    },
    {
      "parameters": {
        "operation": "upload",
        "fileId": "={{$json.files}}"
      },
      "name": "Google Drive Upload",
      "type": "n8n-nodes-base.googleDrive",
      "position": [450, 300]
    },
    {
      "parameters": {
        "command": "cd /var/backend && python3 -m src.pipeline_cli",
        "arguments": "={{JSON.stringify($json)}}"
      },
      "name": "Execute Python Pipeline",
      "type": "n8n-nodes-base.executeCommand",
      "position": [650, 300]
    },
    {
      "parameters": {
        "respondWith": "json",
        "responseBody": "={{$json}}"
      },
      "name": "Response",
      "type": "n8n-nodes-base.respondToWebhook",
      "position": [850, 300]
    }
  ],
  "connections": {
    "Webhook": {
      "main": [[{
        "node": "Google Drive Upload",
        "type": "main",
        "index": 0
      }]]
    },
    "Google Drive Upload": {
      "main": [[{
        "node": "Execute Python Pipeline",
        "type": "main",
        "index": 0
      }]]
    },
    "Execute Python Pipeline": {
      "main": [[{
        "node": "Response",
        "type": "main",
        "index": 0
      }]]
    }
  }
}
```

### 8.2 CLI Python para N8N

#### **arquivo: backend/src/pipeline_cli.py**

```python
"""
CLI para executar pipeline via N8N
"""

import sys
import json
from pipeline import MediaReportPipeline


def main():
    # Ler input do N8N
    if len(sys.argv) > 1:
        input_data = json.loads(sys.argv[1])
    else:
        input_data = json.loads(sys.stdin.read())
    
    # Extrair parâmetros
    briefing = input_data.get("briefing", {})
    file_paths = input_data.get("file_paths", [])
    user_id = input_data.get("user_id")
    
    # Executar pipeline
    pipeline = MediaReportPipeline()
    
    result = pipeline.process_full_report(
        briefing=briefing,
        uploaded_files=file_paths,
        user_id=user_id
    )
    
    # Output JSON para N8N
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
```

### 8.3 Workflow de Chat (Ajustes)

```json
{
  "name": "Chat - Ajustes no Relatório",
  "nodes": [
    {
      "parameters": {
        "httpMethod": "POST",
        "path": "chat-adjust",
        "responseMode": "responseNode"
      },
      "name": "Webhook Chat",
      "type": "n8n-nodes-base.webhook",
      "position": [250, 300]
    },
    {
      "parameters": {
        "command": "cd /var/backend && python3 -m src.chat_cli",
        "arguments": "={{JSON.stringify($json)}}"
      },
      "name": "Execute Chat Agent",
      "type": "n8n-nodes-base.executeCommand",
      "position": [450, 300]
    },
    {
      "parameters": {
        "respondWith": "json",
        "responseBody": "={{$json}}"
      },
      "name": "Response",
      "type": "n8n-nodes-base.respondToWebhook",
      "position": [650, 300]
    }
  ]
}
```

---

## 9. FRONTEND - INTERFACE DO USUÁRIO

### 9.1 Estrutura do Frontend

```
frontend/
├── src/
│   ├── app/
│   │   ├── page.tsx                 # Página principal
│   │   ├── layout.tsx               # Layout global
│   │   ├── api/
│   │   │   └── webhook/
│   │   │       └── route.ts         # API routes
│   │   └── dashboard/
│   │       └── [sessionId]/
│   │           └── page.tsx         # Dashboard do relatório
│   ├── components/
│   │   ├── forms/
│   │   │   ├── BriefingForm.tsx
│   │   │   └── FileUpload.tsx
│   │   ├── chat/
│   │   │   └── ChatInterface.tsx
│   │   ├── report/
│   │   │   ├── ReportCard.tsx
│   │   │   └── StatusIndicator.tsx
│   │   └── ui/                      # shadcn components
│   └── lib/
│       ├── api.ts
│       └── utils.ts
```

### 9.2 Componente Principal

#### **arquivo: frontend/src/components/forms/BriefingForm.tsx**

```typescript
'use client'

import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Label } from '@/components/ui/label'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { Upload, Loader2 } from 'lucide-react'
import { useRouter } from 'next/navigation'

interface BriefingData {
  cliente: string
  objetivo: string
  periodo: string
  programas: string
}

export function BriefingForm() {
  const router = useRouter()
  const [briefing, setBriefing] = useState<BriefingData>({
    cliente: '',
    objetivo: '',
    periodo: '',
    programas: ''
  })
  
  const [files, setFiles] = useState<File[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setFiles(Array.from(e.target.files))
    }
  }
  
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    
    try {
      // Criar FormData
      const formData = new FormData()
      formData.append('briefing', JSON.stringify(briefing))
      
      files.forEach((file, index) => {
        formData.append(`file_${index}`, file)
      })
      
      // Enviar para N8N webhook
      const response = await fetch(process.env.NEXT_PUBLIC_N8N_WEBHOOK_URL!, {
        method: 'POST',
        body: formData
      })
      
      if (!response.ok) {
        throw new Error('Erro ao processar relatório')
      }
      
      const result = await response.json()
      
      if (result.success) {
        // Redirecionar para dashboard
        router.push(`/dashboard/${result.session_id}`)
      } else {
        setError(result.error || 'Erro desconhecido')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao processar')
    } finally {
      setLoading(false)
    }
  }
  
  return (
    <form onSubmit={handleSubmit} className="space-y-6 max-w-4xl mx-auto p-8">
      <Card>
        <CardHeader>
          <CardTitle>Briefing do Relatório</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <Label htmlFor="cliente">Nome do Cliente</Label>
            <Input
              id="cliente"
              placeholder="Ex: Marca X"
              value={briefing.cliente}
              onChange={(e) => setBriefing({...briefing, cliente: e.target.value})}
              required
            />
          </div>
          
          <div>
            <Label htmlFor="objetivo">Objetivo da Análise</Label>
            <Textarea
              id="objetivo"
              placeholder="Ex: Analisar impacto da campanha de TV no site..."
              value={briefing.objetivo}
              onChange={(e) => setBriefing({...briefing, objetivo: e.target.value})}
              rows={4}
              required
            />
          </div>
          
          <div>
            <Label htmlFor="periodo">Período</Label>
            <Input
              id="periodo"
              placeholder="Ex: Janeiro 2025"
              value={briefing.periodo}
              onChange={(e) => setBriefing({...briefing, periodo: e.target.value})}
              required
            />
          </div>
          
          <div>
            <Label htmlFor="programas">Programas de Interesse</Label>
            <Input
              id="programas"
              placeholder="Ex: Novela das 9, Jornal Nacional (separados por vírgula)"
              value={briefing.programas}
              onChange={(e) => setBriefing({...briefing, programas: e.target.value})}
            />
          </div>
        </CardContent>
      </Card>
      
      <Card>
        <CardHeader>
          <CardTitle>Arquivos de Dados</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <Label htmlFor="files">
              Envie seus arquivos (Excel, CSV)
            </Label>
            <div className="mt-2">
              <label className="flex items-center justify-center w-full h-32 px-4 transition bg-white border-2 border-gray-300 border-dashed rounded-md appearance-none cursor-pointer hover:border-gray-400 focus:outline-none">
                <div className="flex flex-col items-center space-y-2">
                  <Upload className="w-8 h-8 text-gray-600" />
                  <span className="font-medium text-gray-600">
                    {files.length > 0 
                      ? `${files.length} arquivo(s) selecionado(s)` 
                      : 'Clique para selecionar arquivos'}
                  </span>
                  <span className="text-xs text-gray-500">
                    XLSX, XLS, CSV (múltiplos arquivos permitidos)
                  </span>
                </div>
                <input
                  id="files"
                  type="file"
                  className="hidden"
                  multiple
                  accept=".xlsx,.xls,.csv"
                  onChange={handleFileChange}
                  required
                />
              </label>
            </div>
            
            {files.length > 0 && (
              <div className="mt-4 space-y-2">
                {files.map((file, index) => (
                  <div key={index} className="flex items-center justify-between p-2 bg-gray-50 rounded">
                    <span className="text-sm">{file.name}</span>
                    <span className="text-xs text-gray-500">
                      {(file.size / 1024).toFixed(2)} KB
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </CardContent>
      </Card>
      
      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-md">
          <p className="text-sm text-red-600">{error}</p>
        </div>
      )}
      
      <Button 
        type="submit" 
        disabled={loading}
        className="w-full"
        size="lg"
      >
        {loading ? (
          <>
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Processando...
          </>
        ) : (
          'Gerar Relatório'
        )}
      </Button>
    </form>
  )
}
```

### 9.3 Dashboard do Relatório

#### **arquivo: frontend/src/app/dashboard/[sessionId]/page.tsx**

```typescript
'use client'

import { useEffect, useState } from 'react'
import { useParams } from 'next/navigation'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { ExternalLink, Download, MessageSquare, Loader2 } from 'lucide-react'
import { ChatInterface } from '@/components/chat/ChatInterface'

interface ReportData {
  success: boolean
  session_id: string
  gamma: {
    url: string
    pdf_url: string
  }
  analysis: {
    output: string
  }
}

export default function DashboardPage() {
  const params = useParams()
  const sessionId = params.sessionId as string
  
  const [report, setReport] = useState<ReportData | null>(null)
  const [loading, setLoading] = useState(true)
  const [showChat, setShowChat] = useState(false)
  
  useEffect(() => {
    fetchReport()
  }, [sessionId])
  
  const fetchReport = async () => {
    try {
      const response = await fetch(`/api/reports/${sessionId}`)
      const data = await response.json()
      setReport(data)
    } catch (err) {
      console.error('Erro ao carregar relatório:', err)
    } finally {
      setLoading(false)
    }
  }
  
  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Loader2 className="w-8 h-8 animate-spin text-gray-600" />
      </div>
    )
  }
  
  if (!report || !report.success) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Card className="max-w-md">
          <CardContent className="pt-6">
            <p className="text-center text-gray-600">
              Relatório não encontrado ou ainda processando...
            </p>
          </CardContent>
        </Card>
      </div>
    )
  }
  
  return (
    <div className="max-w-6xl mx-auto p-8 space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold">Relatório Gerado</h1>
        <Button
          variant="outline"
          onClick={() => setShowChat(!showChat)}
        >
          <MessageSquare className="mr-2 h-4 w-4" />
          {showChat ? 'Fechar Chat' : 'Ajustar Relatório'}
        </Button>
      </div>
      
      <Card>
        <CardHeader>
          <CardTitle>✅ Seu Relatório está Pronto!</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <a
              href={report.gamma.url}
              target="_blank"
              rel="noopener noreferrer"
              className="block"
            >
              <Button className="w-full" size="lg">
                <ExternalLink className="mr-2 h-4 w-4" />
                Ver Apresentação no Gamma
              </Button>
            </a>
            
            {report.gamma.pdf_url && (
              <a
                href={report.gamma.pdf_url}
                download
                className="block"
              >
                <Button variant="outline" className="w-full" size="lg">
                  <Download className="mr-2 h-4 w-4" />
                  Download PDF
                </Button>
              </a>
            )}
          </div>
          
          <div className="p-4 bg-gray-50 rounded-md">
            <p className="text-sm text-gray-600">
              <strong>Session ID:</strong> {sessionId}
            </p>
          </div>
        </CardContent>
      </Card>
      
      <Card>
        <CardHeader>
          <CardTitle>Resumo da Análise</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="prose max-w-none">
            <p className="whitespace-pre-wrap">{report.analysis.output}</p>
          </div>
        </CardContent>
      </Card>
      
      {showChat && (
        <Card>
          <CardHeader>
            <CardTitle>💬 Ajustar Relatório</CardTitle>
          </CardHeader>
          <CardContent>
            <ChatInterface sessionId={sessionId} />
          </CardContent>
        </Card>
      )}
    </div>
  )
}
```

### 9.4 Interface de Chat

#### **arquivo: frontend/src/components/chat/ChatInterface.tsx**

```typescript
'use client'

import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Send, Loader2 } from 'lucide-react'

interface Message {
  role: 'user' | 'assistant'
  content: string
}

interface ChatInterfaceProps {
  sessionId: string
}

export function ChatInterface({ sessionId }: ChatInterfaceProps) {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  
  const sendMessage = async () => {
    if (!input.trim()) return
    
    const userMessage: Message = {
      role: 'user',
      content: input
    }
    
    setMessages(prev => [...prev, userMessage])
    setInput('')
    setLoading(true)
    
    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          session_id: sessionId,
          message: input,
          chat_history: messages
        })
      })
      
      const data = await response.json()
      
      const assistantMessage: Message = {
        role: 'assistant',
        content: data.response
      }
      
      setMessages(prev => [...prev, assistantMessage])
    } catch (err) {
      console.error('Erro no chat:', err)
    } finally {
      setLoading(false)
    }
  }
  
  return (
    <div className="space-y-4">
      <div className="h-96 overflow-y-auto space-y-4 p-4 border rounded-md">
        {messages.length === 0 ? (
          <div className="flex items-center justify-center h-full text-gray-500">
            <p>Comece fazendo uma pergunta ou pedindo ajustes...</p>
          </div>
        ) : (
          messages.map((msg, index) => (
            <div
              key={index}
              className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-[80%] p-3 rounded-lg ${
                  msg.role === 'user'
                    ? 'bg-blue-500 text-white'
                    : 'bg-gray-100 text-gray-900'
                }`}
              >
                <p className="whitespace-pre-wrap">{msg.content}</p>
              </div>
            </div>
          ))
        )}
        
        {loading && (
          <div className="flex justify-start">
            <div className="bg-gray-100 p-3 rounded-lg">
              <Loader2 className="w-5 h-5 animate-spin text-gray-600" />
            </div>
          </div>
        )}
      </div>
      
      <div className="flex gap-2">
        <Input
          placeholder="Ex: Coloca os big numbers no começo..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={(e) => e.key === 'Enter' && !loading && sendMessage()}
          disabled={loading}
        />
        <Button
          onClick={sendMessage}
          disabled={loading || !input.trim()}
        >
          <Send className="h-4 w-4" />
        </Button>
      </div>
    </div>
  )
}
```

---

## 10. DEPLOYMENT E INFRAESTRUTURA

### 10.1 Estrutura de Deploy

```
┌─────────────────────────────────────┐
│   FRONTEND (Vercel)                 │
│   - Next.js                          │
│   - Deploy automático via Git        │
└──────────────┬──────────────────────┘
               │
               │ HTTPS
               │
┌──────────────┴──────────────────────┐
│   BACKEND (VPS Hostinger)           │
│   ├── N8N (porta 5678)              │
│   ├── Python Backend (porta 8000)   │
│   ├── PostgreSQL (porta 5432)       │
│   └── ChromaDB (local)              │
└─────────────────────────────────────┘
```

### 10.2 Docker Compose (VPS)

#### **arquivo: docker-compose.yml**

```yaml
version: '3.8'

services:
  # PostgreSQL
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: media_reports
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    restart: unless-stopped
  
  # N8N
  n8n:
    image: n8nio/n8n:latest
    environment:
      - N8N_BASIC_AUTH_ACTIVE=true
      - N8N_BASIC_AUTH_USER=${N8N_USER}
      - N8N_BASIC_AUTH_PASSWORD=${N8N_PASSWORD}
      - N8N_HOST=${N8N_HOST}
      - N8N_PORT=5678
      - N8N_PROTOCOL=https
      - NODE_ENV=production
      - WEBHOOK_URL=${N8N_WEBHOOK_URL}
      - EXECUTIONS_DATA_SAVE_ON_ERROR=all
      - EXECUTIONS_DATA_SAVE_ON_SUCCESS=all
    volumes:
      - n8n_data:/home/node/.n8n
      - ./n8n/workflows:/home/node/.n8n/workflows
    ports:
      - "5678:5678"
    depends_on:
      - postgres
    restart: unless-stopped
  
  # Backend Python
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - GAMMA_API_KEY=${GAMMA_API_KEY}
      - SERPER_API_KEY=${SERPER_API_KEY}
      - DATABASE_URL=postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/media_reports
      - CHROMA_PERSIST_DIRECTORY=/app/chroma_db
    volumes:
      - ./backend:/app
      - chroma_data:/app/chroma_db
      - uploads:/app/uploads
    ports:
      - "8000:8000"
    depends_on:
      - postgres
    restart: unless-stopped
    command: uvicorn src.api:app --host 0.0.0.0 --port 8000

volumes:
  postgres_data:
  n8n_data:
  chroma_data:
  uploads:
```

### 10.3 Dockerfile do Backend

#### **arquivo: backend/Dockerfile**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Instalar dependências do sistema
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements
COPY requirements.txt .

# Instalar dependências Python
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código
COPY . .

# Criar diretórios
RUN mkdir -p /app/uploads /app/chroma_db

# Expor porta
EXPOSE 8000

# Comando padrão
CMD ["python", "-m", "uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 10.4 Variáveis de Ambiente

#### **arquivo: .env.example**

```bash
# OpenAI
OPENAI_API_KEY=sk-...

# Gamma App
GAMMA_API_KEY=sk-gamma-...

# Serper (Web Search)
SERPER_API_KEY=...

# Database
POSTGRES_USER=admin
POSTGRES_PASSWORD=senha-forte-aqui
DATABASE_URL=postgresql://admin:senha@localhost:5432/media_reports

# N8N
N8N_USER=admin
N8N_PASSWORD=senha-forte
N8N_HOST=n8n.seudominio.com
N8N_WEBHOOK_URL=https://n8n.seudominio.com/webhook

# ChromaDB
CHROMA_PERSIST_DIRECTORY=./chroma_db

# Next.js Frontend
NEXT_PUBLIC_N8N_WEBHOOK_URL=https://n8n.seudominio.com/webhook/generate-report
NEXT_PUBLIC_API_URL=https://api.seudominio.com
```

### 10.5 Setup Script

#### **arquivo: setup.sh**

```bash
#!/bin/bash

echo "🚀 Setup do Projeto de Relatórios de Mídia"
echo "=========================================="

# Criar diretórios
mkdir -p backend/uploads
mkdir -p backend/chroma_db
mkdir -p frontend

# Backend
echo "📦 Instalando dependências do backend..."
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cd ..

# Frontend
echo "📦 Instalando dependências do frontend..."
cd frontend
npm install
cd ..

# Variáveis de ambiente
echo "⚙️  Configurando variáveis de ambiente..."
if [ ! -f backend/.env ]; then
    cp backend/.env.example backend/.env
    echo "Criado backend/.env - CONFIGURE AS CHAVES DE API!"
fi

if [ ! -f frontend/.env.local ]; then
    cp frontend/.env.example frontend/.env.local
    echo "Criado frontend/.env.local - CONFIGURE AS URLs!"
fi

# Database
echo "🗄️  Configurando banco de dados..."
# (assumindo PostgreSQL instalado)
# psql -U postgres -c "CREATE DATABASE media_reports;"

echo ""
echo "✅ Setup concluído!"
echo ""
echo "Próximos passos:"
echo "1. Configure as chaves de API em backend/.env"
echo "2. Configure as URLs em frontend/.env.local"
echo "3. Execute: docker-compose up -d"
echo "4. Acesse N8N em http://localhost:5678"
echo "5. Importe os workflows de n8n/workflows/"
echo ""
```

---

## 11. CASOS DE USO E EXEMPLOS

### 11.1 Caso 1: Análise de Novela

**INPUT:**

```json
{
  "briefing": {
    "cliente": "Marca de Cosméticos X",
    "objetivo": "Medir impacto da novela das 9 no site durante campanha",
    "periodo": "Janeiro 2025",
    "programas": "Novela das 9"
  },
  "arquivos": [
    "ibope_janeiro_novela.xlsx",
    "plano_veiculacao.xlsx",
    "google_analytics_jan.csv"
  ]
}
```

**OUTPUT:**

Apresentação com:
- Audiência média da novela: 32.1 pts
- 15 inserções comerciais
- Uplift de +47% no tráfego web
- ROI: R$ 2.50 por sessão adicional
- Recomendação: Aumentar inserções em 30%

### 11.2 Caso 2: Análise de Futebol

**INPUT:**

```json
{
  "briefing": {
    "cliente": "Patrocinador Esportivo",
    "objetivo": "Analisar impacto de jogos do Brasil no engajamento digital",
    "periodo": "Copa América 2025"
  },
  "arquivos": [
    "ibope_jogos_brasil.xlsx",
    "analytics_copa.csv"
  ]
}
```

**PROCESSAMENTO:**
- Sistema busca automaticamente: "jogos Brasil Copa América 2025"
- Identifica datas e horários dos jogos
- Correlaciona com picos de tráfego
- Gera insights sobre melhor momento para engajar

**OUTPUT:**

Apresentação com:
- Jogos com maior audiência
- Picos de tráfego por jogo
- Melhor horário para posts sociais
- ROI de conteúdo relacionado

---

## 12. TROUBLESHOOTING

### 12.1 Problemas Comuns

#### **Erro: "API key não configurada"**

```bash
# Verificar .env
cat backend/.env | grep API_KEY

# Solução: Adicionar chaves
echo "OPENAI_API_KEY=sk-..." >> backend/.env
echo "GAMMA_API_KEY=sk-gamma-..." >> backend/.env
```

#### **Erro: "ChromaDB não conecta"**

```bash
# Verificar diretório
ls -la backend/chroma_db/

# Permissões
chmod -R 755 backend/chroma_db/

# Resetar ChromaDB
rm -rf backend/chroma_db/*
```

#### **Erro: "Arquivo não identificado"**

Causa: Schema muito diferente do esperado

Solução:
1. Verificar se arquivo tem colunas relevantes
2. Adicionar contexto mais específico no briefing
3. Ajustar prompt do analyzer se necessário

#### **Erro: "Gamma timeout"**

```python
# Aumentar tempo de polling
gamma_client.create_presentation(
    content=narrative,
    max_wait=600  # 10 minutos
)
```

### 12.2 Logs e Debug

```bash
# Logs do N8N
docker-compose logs -f n8n

# Logs do Backend
docker-compose logs -f backend

# Debug Python
python -m pdb backend/src/pipeline.py
```

### 12.3 Performance

**Otimizações:**

1. **Cache de embeddings:**
```python
# Usar cache para evitar reprocessamento
from langchain.embeddings import CacheBackedEmbeddings
from langchain.storage import LocalFileStore

store = LocalFileStore("./cache/")
cached_embedder = CacheBackedEmbeddings.from_bytes_store(
    embeddings, store, namespace="openai_embeddings"
)
```

2. **Batch processing:**
```python
# Processar múltiplos arquivos em paralelo
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=3) as executor:
    results = list(executor.map(analyzer.analyze_file, file_paths))
```

3. **Limitar tamanho de dados enviados ao LLM:**
```python
# Amostrar dados grandes
if len(df) > 1000:
    df_sample = df.sample(n=1000)
else:
    df_sample = df
```

---

## 13. ROADMAP FUTURO

### Fase 1 (MVP) - ✅ Atual
- [x] Análise inteligente de arquivos
- [x] RAG sobre dados tabulares
- [x] Agente com ferramentas
- [x] Integração Gamma
- [x] Frontend básico

### Fase 2 (Melhorias)
- [ ] Suporte a mais formatos (PDF, JSON)
- [ ] Análise de imagens (gráficos em PDFs)
- [ ] Templates customizáveis
- [ ] Histórico de relatórios
- [ ] Comparação entre períodos

### Fase 3 (Avançado)
- [ ] Processamento em tempo real
- [ ] Alertas automáticos
- [ ] Integração com CRMs
- [ ] API pública
- [ ] Mobile app

### Fase 4 (Enterprise)
- [ ] Multi-tenant
- [ ] SSO/SAML
- [ ] Audit logs completos
- [ ] Data warehouse integration
- [ ] Custom LLM fine-tuning

---

## 14. CONCLUSÃO

### 14.1 Resumo do Sistema

Este sistema completo automatiza 100% do processo de geração de relatórios de mídia, usando IA para:

1. **Entender** arquivos sem schema fixo
2. **Analisar** correlações complexas TV↔Web
3. **Enriquecer** com contexto externo
4. **Gerar** apresentações profissionais
5. **Adaptar** via chat conversacional

### 14.2 Arquivos Principais

```
├── INSTRUCOES_PROJETO_RELATORIOS_MIDIA_IA.md    (Parte 1)
├── INSTRUCOES_PARTE_2_AGENT_PIPELINE.md         (Parte 2)
└── INSTRUCOES_PARTE_3_FRONTEND_N8N.md           (Parte 3)
```

### 14.3 Tecnologias-Chave

- **LangChain** - Orquestração de LLM
- **GPT-4** - Análise e geração
- **ChromaDB** - Vector database
- **Gamma API** - Apresentações
- **N8N** - Orquestração de workflows
- **Next.js** - Frontend
- **PostgreSQL** - Database

### 14.4 Diferenciais

1. **Inteligência Adaptativa** - Funciona com qualquer formato
2. **Raciocínio Complexo** - Agente analisa e conecta dados
3. **Contexto Externo** - Busca eventos relevantes
4. **Iterativo** - Chat para ajustes
5. **End-to-End** - Da planilha à apresentação

---

**FIM DA DOCUMENTAÇÃO**

Caio, este documento completo (3 partes) contém TUDO que você e qualquer IA precisam para entender e implementar o projeto. Está pronto para uso! 🚀
