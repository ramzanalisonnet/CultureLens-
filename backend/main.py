"""
CultureLens Backend - FastAPI Application
Main entry point for the CultureLens API server
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import time
import os
from typing import Optional

from schemas.api_models import (
    TextAnalysisRequest,
    SubtextRequest,
    RelationshipRequest,
    AnalysisResponse,
    CulturalExplanation,
    SubtextAnalysis,
    RelationshipGraph,
    HealthResponse
)
from agents import (
    create_cultural_decoder,
    create_subtext_analyzer,
    create_relationship_graph_agent
)
from rag.vector_store import initialize_vector_store

# Global agent instances
cultural_decoder = None
subtext_analyzer = None
relationship_graph_agent = None
vector_store = None

# LLM client (OpenAI compatible)
llm_client = None


def get_llm_client():
    """
    Initialize LLM client (OpenAI compatible API)
    Supports OpenAI, DeepSeek, or any OpenAI-compatible API
    """
    global llm_client
    
    if llm_client is None:
        api_key = os.getenv("OPENAI_API_KEY") or os.getenv("DEEPSEEK_API_KEY")
        api_base = os.getenv("OPENAI_API_BASE") or os.getenv("DEEPSEEK_API_BASE")
        
        if not api_key:
            print("Warning: No API key found. Running in mock mode.")
            return None
        
        try:
            from openai import OpenAI
            
            if api_base:
                llm_client = OpenAI(api_key=api_key, base_url=api_base)
            else:
                llm_client = OpenAI(api_key=api_key)
            
            print("LLM client initialized successfully")
        except ImportError:
            print("Warning: openai package not installed. Running in mock mode.")
            return None
        except Exception as e:
            print(f"Warning: Error initializing LLM client: {e}. Running in mock mode.")
            return None
    
    return llm_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown
    """
    # Startup
    print("Starting CultureLens backend...")
    
    global cultural_decoder, subtext_analyzer, relationship_graph_agent, vector_store
    
    # Initialize vector store
    print("Initializing vector store...")
    vector_store = initialize_vector_store()
    print(f"Vector store initialized with {vector_store.count_documents()} documents")
    
    # Initialize LLM client
    client = get_llm_client()
    
    # Initialize agents
    print("Initializing agents...")
    cultural_decoder = create_cultural_decoder(llm_client=client)
    subtext_analyzer = create_subtext_analyzer(llm_client=client)
    relationship_graph_agent = create_relationship_graph_agent(llm_client=client)
    print("All agents initialized")
    
    print("CultureLens backend ready!")
    
    yield
    
    # Shutdown
    print("Shutting down CultureLens backend...")


# Create FastAPI app
app = FastAPI(
    title="CultureLens API",
    description="AI companion system for understanding Chinese classical literature",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_model=dict)
async def root():
    """Root endpoint"""
    return {
        "message": "CultureLens API",
        "version": "1.0.0",
        "description": "AI companion for Chinese classical literature",
        "endpoints": {
            "/analyze/text": "Complete text analysis (cultural + subtext + relationships)",
            "/analyze/cultural": "Cultural decoding only",
            "/analyze/subtext": "Subtext analysis only",
            "/analyze/relationships": "Relationship graph only",
            "/health": "Health check"
        }
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    components = {
        "api": "healthy",
        "vector_store": "healthy" if vector_store else "not initialized",
        "cultural_decoder": "healthy" if cultural_decoder else "not initialized",
        "subtext_analyzer": "healthy" if subtext_analyzer else "not initialized",
        "relationship_graph": "healthy" if relationship_graph_agent else "not initialized",
        "llm_client": "connected" if llm_client else "mock mode"
    }
    
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        components=components
    )


@app.post("/analyze/text", response_model=AnalysisResponse)
async def analyze_text(request: TextAnalysisRequest):
    """
    Complete text analysis: cultural + subtext + relationships
    
    Returns all three types of analysis in one response
    """
    start_time = time.time()
    
    try:
        # Perform all analyses
        cultural_explanation = cultural_decoder.decode(
            text=request.text,
            context=request.context,
            hsk_level=request.hsk_level
        )
        
        subtext_analysis = subtext_analyzer.analyze(
            text=request.text,
            context=request.context,
            hsk_level=request.hsk_level
        )
        
        relationship_graph = relationship_graph_agent.generate_graph(
            text=request.text,
            context=request.context
        )
        
        processing_time = (time.time() - start_time) * 1000
        
        return AnalysisResponse(
            cultural_explanation=cultural_explanation,
            subtext_analysis=subtext_analysis,
            relationship_graph=relationship_graph,
            hsk_level=request.hsk_level,
            processing_time_ms=processing_time
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")


@app.post("/analyze/cultural", response_model=CulturalExplanation)
async def analyze_cultural(request: TextAnalysisRequest):
    """
    Cultural decoding only
    
    Provides:
    - Literal meaning
    - Cultural symbolism
    - Historical background
    - Western analogy
    - Modern usage
    """
    try:
        print(f"Cultural analysis request: text='{request.text[:30]}...', context='{request.context[:30] if request.context else None}...'")
        explanation = cultural_decoder.decode(
            text=request.text,
            context=request.context,
            hsk_level=request.hsk_level
        )
        print(f"Cultural analysis completed successfully")
        return explanation
    
    except Exception as e:
        print(f"Cultural analysis error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Cultural analysis error: {str(e)}")


@app.post("/analyze/subtext", response_model=SubtextAnalysis)
async def analyze_subtext(request: SubtextRequest):
    """
    Subtext analysis only
    
    Provides:
    - Surface meaning
    - Implied meaning
    - Emotional tone
    - Hidden intention
    - Cultural reason for indirection
    """
    try:
        analysis = subtext_analyzer.analyze(
            text=request.text,
            speaker=request.speaker,
            context=request.context,
            hsk_level=request.hsk_level
        )
        return analysis
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Subtext analysis error: {str(e)}")


@app.post("/analyze/relationships", response_model=RelationshipGraph)
async def analyze_relationships(request: RelationshipRequest):
    """
    Relationship graph generation only
    
    Provides:
    - Extracted characters
    - Relationships with types and sentiments
    - D3.js compatible graph structure
    """
    try:
        graph = relationship_graph_agent.generate_graph(
            text=request.text,
            context=request.context,
            existing_characters=request.existing_characters
        )
        return graph
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Relationship analysis error: {str(e)}")


@app.get("/stats")
async def get_stats():
    """Get system statistics"""
    doc_count = vector_store.count_documents() if vector_store else 0
    
    return {
        "vector_store_documents": doc_count,
        "agents_active": all([cultural_decoder, subtext_analyzer, relationship_graph_agent]),
        "llm_mode": "connected" if llm_client else "mock"
    }


if __name__ == "__main__":
    import uvicorn
    
    # Get port from environment or use default
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    print(f"Starting CultureLens API server on {host}:{port}")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )
