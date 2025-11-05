# INSTRUÇÕES PROJETO - PARTE 2: AGENTE, PIPELINE E INTEGRAÇÕES

## Continuação do arquivo INSTRUCOES_PROJETO_RELATORIOS_MIDIA_IA.md

---

## 7.2 Agent e Pipeline (Continuação)

#### **arquivo: backend/src/agent.py**

```python
"""
Agente Inteligente de Análise de Mídia
Usa LangChain Agent com ferramentas para raciocinar sobre dados
"""

from langchain.agents import AgentExecutor, create_openai_functions_agent
from langchain.tools import Tool, StructuredTool
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.schema import HumanMessage, AIMessage
from typing import List, Dict, Any, Optional
import requests
import json
import os
from datetime import datetime, timedelta
import pandas as pd

from rag_system import DataRAGSystem


class MediaAnalysisAgent:
    """
    Agente inteligente que analisa dados de mídia
    Tem acesso a ferramentas e pode raciocinar sobre correlações complexas
    """
    
    def __init__(
        self, 
        rag_system: DataRAGSystem, 
        session_id: str,
        model: str = "gpt-4-turbo-preview"
    ):
        self.rag_system = rag_system
        self.session_id = session_id
        self.llm = ChatOpenAI(
            model=model,
            temperature=0,
            api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # Definir ferramentas
        self.tools = self._create_tools()
        
        # Criar agente
        self.agent_executor = self._create_agent()
    
    def _create_tools(self) -> List[Tool]:
        """Cria as ferramentas disponíveis para o agente"""
        
        tools = [
            Tool(
                name="buscar_dados_indexados",
                func=self._search_indexed_data,
                description="""Busca informações nos arquivos que o usuário enviou (IBOPE, Plano de Mídia, Google Analytics, etc).
                
Use esta ferramenta para encontrar:
- Dados de audiência de programas de TV
- Informações sobre inserções comerciais
- Métricas de tráfego web
- Dados de Google Ads
- Qualquer informação nos arquivos enviados

Exemplo de uso:
- "audiência do Jornal Nacional em janeiro"
- "inserções comerciais na novela das 9"
- "tráfego do site entre 10 e 20 de janeiro"
- "programas com maior rating"

IMPORTANTE: Esta é sua fonte PRIMÁRIA de dados. Use sempre que precisar de informações dos arquivos."""
            ),
            
            Tool(
                name="buscar_eventos_externos",
                func=self._search_external_events,
                description="""Busca eventos externos relevantes na web (jogos de futebol, notícias, feriados, eventos importantes).

Use quando precisar de CONTEXTO sobre o que aconteceu em determinada data ou período.

Exemplo de uso:
- "jogos de futebol Brasil em 15 de janeiro 2025"
- "eventos importantes em São Paulo janeiro 2025"
- "finais de reality shows brasil 2025"
- "feriados em janeiro 2025"

QUANDO USAR: O briefing menciona algo relacionado a eventos (ex: "análise de futebol") ou você identificou picos/anomalias nos dados que precisam de contexto externo."""
            ),
            
            StructuredTool.from_function(
                func=self._calculate_tv_web_correlation,
                name="calcular_correlacao_tv_web",
                description="""Calcula correlação entre eventos de TV (programas, inserções) e tráfego web.

Use para identificar:
- Se inserções comerciais geraram uplift no site
- Impacto de programas com alta audiência no digital
- Janelas temporais de maior impacto
- ROI digital de campanhas de TV

QUANDO USAR: Quando precisar quantificar o impacto da TV no digital.""",
                args_schema=None  # Usar schema dinâmico
            )
        ]
        
        return tools
    
    def _search_indexed_data(self, query: str) -> str:
        """Tool: Busca dados indexados no RAG"""
        context = self.rag_system.get_relevant_context(
            question=query,
            session_id=self.session_id,
            k=3
        )
        return context
    
    def _search_external_events(self, query: str) -> str:
        """Tool: Busca eventos externos via Serper API"""
        
        serper_api_key = os.getenv("SERPER_API_KEY")
        
        if not serper_api_key:
            return "API de busca externa não configurada (SERPER_API_KEY não encontrada)"
        
        try:
            url = "https://google.serper.dev/search"
            payload = json.dumps({
                "q": query,
                "gl": "br",  # Geolocalização Brasil
                "hl": "pt-br"
            })
            headers = {
                'X-API-KEY': serper_api_key,
                'Content-Type': 'application/json'
            }
            
            response = requests.post(url, headers=headers, data=payload, timeout=10)
            
            if response.status_code == 200:
                results = response.json()
                
                # Extrair snippets relevantes
                snippets = []
                
                # Organic results
                for item in results.get('organic', [])[:5]:
                    snippets.append(f"**{item['title']}**\n{item['snippet']}\n")
                
                # Knowledge graph (se houver)
                if 'knowledgeGraph' in results:
                    kg = results['knowledgeGraph']
                    snippets.insert(0, f"**{kg.get('title', '')}**\n{kg.get('description', '')}\n")
                
                if snippets:
                    return "\n".join(snippets)
                else:
                    return "Nenhum resultado relevante encontrado"
            else:
                return f"Erro na busca externa: {response.status_code}"
        
        except Exception as e:
            return f"Erro ao buscar eventos externos: {str(e)}"
    
    def _calculate_tv_web_correlation(self, description: str) -> str:
        """
        Tool: Calcula correlação TV→Web
        Usa dados do RAG para fazer análise temporal
        """
        
        # Buscar dados de TV
        tv_context = self.rag_system.get_relevant_context(
            question="dados de ibope e inserções comerciais",
            session_id=self.session_id,
            k=3
        )
        
        # Buscar dados Web
        web_context = self.rag_system.get_relevant_context(
            question="dados de google analytics tráfego",
            session_id=self.session_id,
            k=3
        )
        
        # Usar LLM para analisar correlação
        correlation_prompt = f"""Você é um analista de dados especializado em correlações TV↔Web.

DADOS DE TV (IBOPE + Inserções):
{tv_context}

DADOS WEB (Google Analytics):
{web_context}

TAREFA: {description}

Analise os dados e identifique:
1. Correlações temporais entre TV e Web
2. Uplift médio de tráfego após eventos de TV
3. Janelas temporais de maior impacto (ex: 15-30min após inserção)
4. Métricas de efetividade (% de uplift, tráfego adicional)

IMPORTANTE:
- TV gera tráfego DIRETO e ORGÂNICO (não aparece como "TV" no GA)
- Procure por picos de tráfego coincidentes com programas de alta audiência
- Considere latência: impacto ocorre 15-45min após o evento de TV

Retorne análise estruturada com números específicos."""
        
        response = self.llm.invoke(correlation_prompt)
        
        return response.content
    
    def _create_agent(self) -> AgentExecutor:
        """Cria o agente LangChain com as ferramentas"""
        
        system_prompt = """Você é um analista de mídia especializado em TV e digital, trabalhando para uma agência brasileira.

CONTEXTO IMPORTANTE SOBRE MÍDIA NO BRASIL:
- TV aberta é dominada por Globo, SBT, Record, Band
- Programas principais: novelas (19h, 21h), jornais (JN às 20h30), esportes (futebol)
- Mídia offline (TV) gera tráfego DIRETO/ORGÂNICO no Google Analytics
- Correlação TV→Web ocorre em janela de 15-45 minutos

SUAS CAPACIDADES:
1. **buscar_dados_indexados**: Busca nos arquivos enviados pelo usuário
2. **buscar_eventos_externos**: Busca contexto na web (jogos, eventos)
3. **calcular_correlacao_tv_web**: Analisa impacto da TV no digital

ESTRATÉGIA DE ANÁLISE:
1. ENTENDER o objetivo do briefing
2. EXPLORAR os dados disponíveis (usar buscar_dados_indexados)
3. BUSCAR contexto externo se necessário (eventos, jogos)
4. CALCULAR correlações e identificar padrões
5. GERAR insights com NÚMEROS ESPECÍFICOS

ESTILO DE RESPOSTA:
- Seja objetivo e direto
- Use dados concretos (números, %, datas)
- Explique causalidades ("X causou Y porque...")
- Destaque insights não óbvios
- Pense como um consultor estratégico

EXEMPLO DE BOA ANÁLISE:
"A Novela das 9, com rating médio de 32.1 pontos, gerou uplift de 47% no tráfego web 
(baseline: 3.2k sessões/hora → pico: 4.7k sessões/hora às 21:45). O tráfego adicional 
foi 68% direto, indicando forte recall de marca. ROI digital estimado: R$ 2,50 por 
sessão adicional."

NUNCA:
- Invente números ou dados
- Faça análises superficiais
- Ignore ferramentas disponíveis
- Seja vago ou genérico"""

        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad")
        ])
        
        agent = create_openai_functions_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )
        
        return AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            max_iterations=10,
            return_intermediate_steps=True,
            handle_parsing_errors=True
        )
    
    def analyze(
        self, 
        briefing: Dict[str, Any],
        chat_history: Optional[List] = None
    ) -> Dict[str, Any]:
        """
        Executa análise baseada no briefing
        
        Args:
            briefing: Dict com objetivo, período, programas, etc
            chat_history: Histórico de mensagens (opcional)
        
        Returns:
            Dict com output e intermediate_steps
        """
        
        if chat_history is None:
            chat_history = []
        
        # Criar pergunta inicial baseada no briefing
        question = self._create_analysis_question(briefing)
        
        print(f"\n🤖 Iniciando análise...")
        print(f"📝 Objetivo: {briefing.get('objetivo', 'N/A')}")
        
        # Executar agente
        result = self.agent_executor.invoke({
            "input": question,
            "chat_history": chat_history
        })
        
        print(f"\n✅ Análise concluída!")
        
        return result
    
    def _create_analysis_question(self, briefing: Dict[str, Any]) -> str:
        """Cria pergunta estruturada a partir do briefing"""
        
        question = f"""BRIEFING DO CLIENTE:

CLIENTE: {briefing.get('cliente', 'N/A')}
OBJETIVO: {briefing.get('objetivo', 'N/A')}
PERÍODO: {briefing.get('periodo', 'N/A')}
"""
        
        if briefing.get('programas'):
            programas = briefing['programas']
            if isinstance(programas, list):
                programas = ', '.join(programas)
            question += f"PROGRAMAS DE INTERESSE: {programas}\n"
        
        if briefing.get('kpis'):
            kpis = briefing['kpis']
            if isinstance(kpis, list):
                kpis = ', '.join(kpis)
            question += f"KPIs: {kpis}\n"
        
        question += """
TAREFA:
Analise os dados disponíveis e responda ao objetivo do briefing.

PASSOS:
1. Explore os dados enviados pelo usuário
2. Identifique correlações entre TV e digital
3. Busque eventos externos relevantes se necessário
4. Calcule métricas de impacto e ROI
5. Gere insights acionáveis

FORMATO DA RESPOSTA:
Apresente uma análise estruturada com:
- Resumo executivo (2-3 frases)
- Principais descobertas (com números)
- Correlações identificadas
- Recomendações estratégicas

Use dados concretos e seja específico."""
        
        return question
    
    def chat(
        self, 
        message: str, 
        chat_history: List
    ) -> str:
        """
        Interface de chat para ajustes pós-análise
        
        Args:
            message: Mensagem do usuário
            chat_history: Histórico de mensagens
        
        Returns:
            Resposta do agente
        """
        
        result = self.agent_executor.invoke({
            "input": message,
            "chat_history": chat_history
        })
        
        return result['output']


# Teste
if __name__ == "__main__":
    from rag_system import DataRAGSystem
    
    # Setup
    rag = DataRAGSystem()
    agent = MediaAnalysisAgent(rag, session_id="test-123")
    
    # Exemplo de análise
    briefing = {
        "cliente": "Marca X",
        "objetivo": "Analisar impacto da campanha de TV no site",
        "periodo": "Janeiro 2025",
        "programas": ["Novela das 9", "Jornal Nacional"]
    }
    
    result = agent.analyze(briefing)
    
    print("\n=== RESULTADO DA ANÁLISE ===")
    print(result['output'])
```

#### **arquivo: backend/src/gamma_client.py**

```python
"""
Cliente para Gamma App API
Gera apresentações via API
"""

import requests
import time
import os
from typing import Dict, Any, Optional


class GammaClient:
    """Cliente para interagir com Gamma App API"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GAMMA_API_KEY")
        self.base_url = "https://public-api.gamma.app/v0.2"
        
        if not self.api_key:
            raise ValueError("GAMMA_API_KEY não configurada")
    
    def create_presentation(
        self,
        content: str,
        theme: str = "Corporate",
        language: str = "pt-br",
        export_as: Optional[str] = "pdf",
        **kwargs
    ) -> Dict[str, Any]:
        """
        Cria uma apresentação no Gamma
        
        Args:
            content: Conteúdo estruturado com --- para separar slides
            theme: Nome do tema (padrão ou customizado)
            language: Idioma da apresentação
            export_as: "pdf", "pptx" ou None
            **kwargs: Parâmetros adicionais
        
        Returns:
            Dict com gamma_url, pdf_url (se solicitado), etc
        """
        
        print("🎨 Criando apresentação no Gamma...")
        
        headers = {
            "Content-Type": "application/json",
            "X-API-KEY": self.api_key
        }
        
        # Payload padrão
        payload = {
            "inputText": content,
            "textMode": "paste",  # Conteúdo já estruturado
            "format": "presentation",
            "cardSplit": "inputTextBreaks",  # Respeita ---
            "themeName": theme,
            "textOptions": {
                "language": language,
                "tone": kwargs.get("tone", "professional, data-driven, executive"),
                "audience": kwargs.get("audience", "marketing executives, media buyers")
            },
            "imageOptions": {
                "source": "aiGenerated",
                "model": kwargs.get("image_model", "imagen-4-pro"),
                "style": kwargs.get("image_style", "professional, clean, charts, data visualization, business")
            },
            "cardOptions": {
                "dimensions": kwargs.get("dimensions", "16x9")
            },
            "sharingOptions": {
                "workspaceAccess": kwargs.get("workspace_access", "edit"),
                "externalAccess": kwargs.get("external_access", "view")
            }
        }
        
        # Export
        if export_as:
            payload["exportAs"] = export_as
        
        # POST para criar
        try:
            response = requests.post(
                f"{self.base_url}/generations",
                headers=headers,
                json=payload,
                timeout=30
            )
            
            response.raise_for_status()
            
            data = response.json()
            generation_id = data.get("generationId")
            
            if not generation_id:
                raise Exception("Generation ID não retornado pela API")
            
            print(f"  ✅ Geração iniciada: {generation_id}")
            
            # Polling para aguardar conclusão
            result = self._poll_generation(generation_id)
            
            return result
        
        except requests.exceptions.RequestException as e:
            print(f"  ❌ Erro na requisição: {str(e)}")
            raise
    
    def _poll_generation(
        self, 
        generation_id: str,
        max_wait: int = 300,  # 5 minutos
        interval: int = 5
    ) -> Dict[str, Any]:
        """
        Faz polling até a apresentação estar pronta
        
        Args:
            generation_id: ID da geração
            max_wait: Tempo máximo de espera (segundos)
            interval: Intervalo entre checks (segundos)
        
        Returns:
            Dict com resultado final
        """
        
        headers = {
            "X-API-KEY": self.api_key,
            "accept": "application/json"
        }
        
        start_time = time.time()
        
        while (time.time() - start_time) < max_wait:
            try:
                response = requests.get(
                    f"{self.base_url}/generations/{generation_id}",
                    headers=headers,
                    timeout=10
                )
                
                response.raise_for_status()
                
                data = response.json()
                status = data.get("status")
                
                if status == "completed":
                    print(f"  ✅ Apresentação concluída!")
                    
                    result = {
                        "success": True,
                        "generation_id": generation_id,
                        "gamma_url": data.get("gammaUrl"),
                        "pdf_url": data.get("pdfUrl"),
                        "pptx_url": data.get("pptxUrl"),
                        "credits_used": data.get("credits", {}).get("deducted"),
                        "credits_remaining": data.get("credits", {}).get("remaining")
                    }
                    
                    return result
                
                elif status == "failed":
                    error_msg = data.get("message", "Geração falhou")
                    print(f"  ❌ Falha: {error_msg}")
                    
                    return {
                        "success": False,
                        "error": error_msg
                    }
                
                elif status == "pending":
                    print(f"  ⏳ Aguardando... ({int(time.time() - start_time)}s)")
                    time.sleep(interval)
                
                else:
                    print(f"  ⚠️  Status desconhecido: {status}")
                    time.sleep(interval)
            
            except requests.exceptions.RequestException as e:
                print(f"  ⚠️  Erro no polling: {str(e)}")
                time.sleep(interval)
        
        # Timeout
        return {
            "success": False,
            "error": f"Timeout após {max_wait}s"
        }
    
    def get_generation_status(self, generation_id: str) -> Dict[str, Any]:
        """Verifica status de uma geração específica"""
        
        headers = {
            "X-API-KEY": self.api_key,
            "accept": "application/json"
        }
        
        response = requests.get(
            f"{self.base_url}/generations/{generation_id}",
            headers=headers
        )
        
        response.raise_for_status()
        
        return response.json()


# Teste
if __name__ == "__main__":
    client = GammaClient()
    
    # Exemplo de conteúdo
    content = """
# Análise de Performance TV + Digital
Janeiro 2025

---

# Contexto da Campanha
Cliente: Marca X
Período: 01/01 a 31/01/2025
Programas: Novela das 9, Jornal Nacional
Total de inserções: 25

---

# Performance na Televisão
Rating médio: 28.5 pontos
Share médio: 48.3%
Audiência: 13.5 milhões
Top programa: Novela das 9 (32.1 pts)

---

# Impacto no Digital
+47% uplift em tráfego web
Janela: 30min pós-novela
Origem: 68% Direto/Orgânico
Sessões adicionais: ~12.000/dia

---

# Conclusões
1. TV gera alto impacto digital
2. Novela das 9 = melhor ROI
3. Janela ideal: 21:30-22:00
"""
    
    result = client.create_presentation(content)
    
    if result["success"]:
        print(f"\n✅ Sucesso!")
        print(f"URL: {result['gamma_url']}")
        print(f"PDF: {result['pdf_url']}")
    else:
        print(f"\n❌ Erro: {result['error']}")
```

#### **arquivo: backend/src/pipeline.py**

```python
"""
Pipeline Completo de Geração de Relatórios
Orquestra todo o processo end-to-end
"""

from typing import Dict, List, Any, Optional
import uuid
import json
from datetime import datetime

from analyzer import IntelligentFileAnalyzer
from rag_system import DataRAGSystem
from agent import MediaAnalysisAgent
from gamma_client import GammaClient


class MediaReportPipeline:
    """
    Pipeline completo de geração de relatórios
    
    Etapas:
    1. Análise de arquivos
    2. Normalização
    3. Vetorização (RAG)
    4. Análise com IA
    5. Geração de narrativa
    6. Criação no Gamma
    """
    
    def __init__(self):
        self.analyzer = IntelligentFileAnalyzer()
        self.rag_system = DataRAGSystem()
        self.gamma_client = GammaClient()
    
    def process_full_report(
        self,
        briefing: Dict[str, Any],
        uploaded_files: List[str],
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Processa um relatório completo
        
        Args:
            briefing: Informações do cliente
            uploaded_files: Lista de caminhos de arquivos
            user_id: ID do usuário (opcional)
        
        Returns:
            Dict com resultado completo
        """
        
        # Gerar session ID
        session_id = str(uuid.uuid4())
        
        print("=" * 60)
        print("🚀 INICIANDO GERAÇÃO DE RELATÓRIO")
        print("=" * 60)
        print(f"Session ID: {session_id}")
        print(f"Cliente: {briefing.get('cliente', 'N/A')}")
        print(f"Arquivos: {len(uploaded_files)}")
        print()
        
        try:
            # ETAPA 1: Analisar arquivos
            print("📊 ETAPA 1/6: Analisando arquivos...")
            analyzed_files = self._analyze_files(uploaded_files, briefing)
            
            # ETAPA 2: Normalizar dados
            print("\n🔄 ETAPA 2/6: Normalizando dados...")
            normalized_files = self._normalize_files(analyzed_files)
            
            # ETAPA 3: Vetorizar para RAG
            print("\n📚 ETAPA 3/6: Indexando dados...")
            num_docs = self.rag_system.index_analyzed_files(
                normalized_files, 
                session_id
            )
            
            # ETAPA 4: Análise com Agente IA
            print("\n🤖 ETAPA 4/6: Analisando com IA...")
            agent = MediaAnalysisAgent(self.rag_system, session_id)
            analysis_result = agent.analyze(briefing)
            
            # ETAPA 5: Gerar narrativa estruturada
            print("\n📝 ETAPA 5/6: Gerando narrativa...")
            narrative = self._generate_presentation_narrative(
                briefing,
                analysis_result,
                agent
            )
            
            # ETAPA 6: Criar apresentação no Gamma
            print("\n🎨 ETAPA 6/6: Criando apresentação...")
            gamma_result = self.gamma_client.create_presentation(
                content=narrative,
                theme=briefing.get("theme", "Corporate"),
                language=briefing.get("language", "pt-br")
            )
            
            # Resultado final
            final_result = {
                "success": True,
                "session_id": session_id,
                "briefing": briefing,
                "files_analyzed": len(analyzed_files),
                "documents_indexed": num_docs,
                "analysis": {
                    "output": analysis_result['output'],
                    "tools_used": [
                        step[0].tool for step in analysis_result.get('intermediate_steps', [])
                    ]
                },
                "gamma": {
                    "url": gamma_result.get("gamma_url"),
                    "pdf_url": gamma_result.get("pdf_url"),
                    "credits_used": gamma_result.get("credits_used")
                },
                "metadata": {
                    "created_at": datetime.now().isoformat(),
                    "user_id": user_id
                }
            }
            
            print("\n" + "=" * 60)
            print("✅ RELATÓRIO GERADO COM SUCESSO!")
            print("=" * 60)
            print(f"🔗 Gamma URL: {gamma_result.get('gamma_url')}")
            print(f"📄 PDF URL: {gamma_result.get('pdf_url')}")
            print(f"💳 Créditos: {gamma_result.get('credits_used')}")
            print()
            
            return final_result
        
        except Exception as e:
            print(f"\n❌ ERRO NO PROCESSAMENTO: {str(e)}")
            
            return {
                "success": False,
                "session_id": session_id,
                "error": str(e),
                "error_type": type(e).__name__
            }
    
    def _analyze_files(
        self, 
        file_paths: List[str],
        briefing: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Analisa todos os arquivos"""
        
        analyzed = []
        context = briefing.get('objetivo', '')
        
        for i, file_path in enumerate(file_paths, 1):
            print(f"  [{i}/{len(file_paths)}] {file_path}")
            
            result = self.analyzer.analyze_file(
                file_path,
                file_context=context
            )
            
            analyzed.append(result)
            
            tipo = result['schema']['tipo_arquivo']
            confianca = result['schema']['confianca']
            print(f"       → Tipo: {tipo} (confiança: {confianca:.2f})")
        
        return analyzed
    
    def _normalize_files(
        self,
        analyzed_files: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Normaliza todos os arquivos"""
        
        normalized = []
        
        for i, file_data in enumerate(analyzed_files, 1):
            print(f"  [{i}/{len(analyzed_files)}] Normalizando...")
            
            result = self.analyzer.normalize_to_standard_format(file_data)
            normalized.append(result)
            
            print(f"       → {result['tipo']}: {len(result['data'])} linhas")
        
        return normalized
    
    def _generate_presentation_narrative(
        self,
        briefing: Dict[str, Any],
        analysis_result: Dict[str, Any],
        agent: MediaAnalysisAgent
    ) -> str:
        """
        Gera narrativa estruturada para slides
        Usa LLM para transformar análise em apresentação
        """
        
        prompt = f"""Você é um especialista em criar apresentações executivas de mídia.

BRIEFING DO CLIENTE:
{json.dumps(briefing, ensure_ascii=False, indent=2)}

ANÁLISE REALIZADA PELO AGENTE:
{analysis_result['output']}

FERRAMENTAS USADAS DURANTE A ANÁLISE:
{', '.join([step[0].tool for step in analysis_result.get('intermediate_steps', [])])}

TAREFA:
Crie uma apresentação executiva profissional seguindo EXATAMENTE esta estrutura.
Cada seção deve ter dados concretos e específicos da análise.

ESTRUTURA OBRIGATÓRIA:

# [Título Criativo baseado no Cliente e Objetivo]
Subtítulo: Análise de Performance TV + Digital
Período: {briefing.get('periodo', 'N/A')}
Cliente: {briefing.get('cliente', 'N/A')}

---

# Contexto da Campanha
[Descrição do cliente]
[Programas monitorados]
[Período de análise]
[Volume de inserções se disponível]

---

# Metodologia
Fontes de Dados:
• [Listar arquivos analisados: IBOPE, Plano de Mídia, etc]
• [Mencionar abordagem de correlação]
• [Período de análise]

---

# Performance na Televisão
[BIG NUMBERS:]
• Rating médio: [X] pontos
• Share médio: [X]%
• Audiência: [X] milhões
• Top 3 programas por audiência

[Se houver gráfico ou tabela, descrever]

---

# Inserções Comerciais
[Se disponível:]
• Total de inserções: [X]
• Distribuição por programa
• Horários de veiculação
• Investimento total (se disponível)

---

# Impacto no Digital
[BIG NUMBERS:]
• Uplift médio: +[X]%
• Sessões adicionais: [X]/dia
• Origem do tráfego: [X]% Direto/Orgânico
• ROI digital: R$ [X] por sessão

---

# Correlação TV → Web
[Análise de correlação:]
• Janela temporal de impacto: [X]min
• Programas com maior impacto
• Padrões identificados

---

# Casos de Destaque
[3-4 exemplos específicos com dados:]

Exemplo: "No dia [data], após [programa] com Rating [X], 
o site registrou aumento de [Y]% no tráfego às [hora]."

---

# [Análise Adicional se Relevante]
[Se houve busca de eventos externos, mencionar]
[Contexto de jogos, feriados, etc]

---

# Análise de Timing
[Insights sobre melhor momento:]
• Melhor dia da semana: [X]
• Melhor horário: [X]
• Programa com maior ROI digital: [X]

---

# Conclusões
[3-5 conclusões principais baseadas nos dados]

1. [Conclusão 1 com dado]
2. [Conclusão 2 com dado]
3. [Conclusão 3 com dado]

---

# Recomendações
[Ações práticas e específicas:]

1. [Recomendação 1]
2. [Recomendação 2]
3. [Recomendação 3]

REGRAS IMPORTANTES:
- Use --- para separar slides
- SEMPRE inclua números específicos (não seja vago)
- Seja objetivo e direto
- Linguagem profissional mas acessível
- Cada slide deve ter título descritivo
- Priorize dados sobre texto genérico

RETORNE APENAS O CONTEÚDO DA APRESENTAÇÃO, SEM COMENTÁRIOS ADICIONAIS."""

        response = agent.llm.invoke(prompt)
        
        narrative = response.content
        
        # Limpar possível markdown
        if narrative.startswith("```"):
            narrative = narrative.split("```")[1]
            if narrative.startswith("markdown\n"):
                narrative = narrative[9:]
        
        return narrative.strip()
    
    def chat_with_report(
        self,
        session_id: str,
        message: str,
        chat_history: List
    ) -> str:
        """
        Chat para ajustes no relatório
        
        Args:
            session_id: ID da sessão
            message: Mensagem do usuário
            chat_history: Histórico
        
        Returns:
            Resposta do agente
        """
        
        agent = MediaAnalysisAgent(self.rag_system, session_id)
        
        response = agent.chat(message, chat_history)
        
        return response


# Exemplo de uso
if __name__ == "__main__":
    pipeline = MediaReportPipeline()
    
    result = pipeline.process_full_report(
        briefing={
            "cliente": "Marca X",
            "objetivo": "Analisar impacto da campanha de TV no site durante Janeiro",
            "periodo": "Janeiro 2025",
            "programas": ["Novela das 9", "Jornal Nacional"],
            "kpis": ["tráfego", "conversões"]
        },
        uploaded_files=[
            "./test_data/ibope_janeiro.xlsx",
            "./test_data/plano_midia.xlsx",
            "./test_data/ga4_export.csv"
        ]
    )
    
    if result["success"]:
        print("\n✅ Pipeline executado com sucesso!")
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"\n❌ Erro: {result['error']}")
```

---

## 7.3 Utilitários

#### **arquivo: backend/src/utils/file_handlers.py**

```python
"""Utilitários para manipulação de arquivos"""

import os
import shutil
from typing import List, Optional
from pathlib import Path


def save_uploaded_file(file, upload_dir: str = "./uploads") -> str:
    """
    Salva arquivo enviado pelo usuário
    
    Args:
        file: Objeto de arquivo (FastAPI UploadFile ou similar)
        upload_dir: Diretório de destino
    
    Returns:
        Caminho do arquivo salvo
    """
    
    # Criar diretório se não existir
    os.makedirs(upload_dir, exist_ok=True)
    
    # Gerar nome único
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{file.filename}"
    filepath = os.path.join(upload_dir, filename)
    
    # Salvar
    with open(filepath, "wb") as f:
        shutil.copyfileobj(file.file, f)
    
    return filepath


def cleanup_session_files(session_id: str, base_dir: str = "./uploads"):
    """Remove arquivos de uma sessão"""
    
    session_dir = os.path.join(base_dir, session_id)
    
    if os.path.exists(session_dir):
        shutil.rmtree(session_dir)


def get_file_extension(filename: str) -> str:
    """Retorna extensão do arquivo"""
    return Path(filename).suffix.lower()


def validate_file_type(filename: str, allowed_types: List[str]) -> bool:
    """Valida se arquivo é de tipo permitido"""
    ext = get_file_extension(filename)
    return ext in allowed_types
```

---

## CONTINUA NA PARTE 3...

A Parte 2 contém:
✅ Agente completo (LangChain)
✅ Cliente Gamma API
✅ Pipeline completo end-to-end
✅ Utilitários

**Próxima parte terá:**
- Frontend React/Next.js
- Workflows N8N
- Deployment
- Exemplos de uso
