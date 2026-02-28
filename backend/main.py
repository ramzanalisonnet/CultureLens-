"""
CultureLens Backend - FastAPI Application
Main entry point for the CultureLens API server
"""

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from contextlib import asynccontextmanager
import asyncio
import io
import json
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
    HealthResponse,
    SessionCreate,
    AnnotationCreate,
    AnnotationUpdate,
    AnnotationSession,
    Annotation,
    AnnotationListResponse,
    SessionListResponse,
)
from agents import (
    create_cultural_decoder,
    create_subtext_analyzer,
    create_relationship_graph_agent
)
from annotations import get_annotation_manager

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
        # Check if mock mode is explicitly enabled
        mode = os.getenv("MODE", "mock").strip().lower()
        if mode == "mock":
            print("Running in MOCK mode (MODE=mock). LLM client disabled.")
            return None
        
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
            
            print(f"LLM client initialized successfully (model: {os.getenv('LLM_MODEL', 'gpt-4')})")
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
    
    # Initialize LLM client first (checks MODE)
    client = get_llm_client()
    
    # Initialize vector store (shared singleton used by agents)
    print("Initializing vector store...")
    from rag.vector_store import get_vector_store
    vector_store = get_vector_store()
    print(f"Vector store initialized with {vector_store.count_documents()} documents")
    
    # Initialize agents (they share the same vector store singleton)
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
            "/audio/pronounce": "Chinese text-to-speech pronunciation",
            "/audio/voices": "List available TTS voices",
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
    
    if not request.text or not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    
    try:
        # Run all three analyses in parallel using asyncio
        loop = asyncio.get_event_loop()
        
        cultural_task = loop.run_in_executor(None, lambda: cultural_decoder.decode(
            text=request.text,
            context=request.context,
            hsk_level=request.hsk_level
        ))
        
        subtext_task = loop.run_in_executor(None, lambda: subtext_analyzer.analyze(
            text=request.text,
            context=request.context,
            hsk_level=request.hsk_level
        ))
        
        relationship_task = loop.run_in_executor(None, lambda: relationship_graph_agent.generate_graph(
            text=request.text,
            context=request.context
        ))
        
        cultural_explanation, subtext_analysis, relationship_graph = await asyncio.gather(
            cultural_task, subtext_task, relationship_task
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
    """Cultural decoding only."""
    try:
        explanation = cultural_decoder.decode(
            text=request.text,
            context=request.context,
            hsk_level=request.hsk_level
        )
        return explanation
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cultural analysis error: {str(e)}")


@app.post("/analyze/subtext", response_model=SubtextAnalysis)
async def analyze_subtext(request: SubtextRequest):
    """Subtext analysis only."""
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
    """Relationship graph generation only."""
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
    mgr = get_annotation_manager()
    
    return {
        "vector_store_documents": doc_count,
        "agents_active": all([cultural_decoder, subtext_analyzer, relationship_graph_agent]),
        "llm_mode": "connected" if llm_client else "mock",
        "annotation_sessions": len(mgr.list_sessions()),
    }


# ─── Audio Pronunciation Endpoint ─────────────────────────────────────────────

# Available Chinese voices (edge-tts)
CHINESE_VOICES = {
    "xiaoxiao": "zh-CN-XiaoxiaoNeural",   # Female, warm & natural (default)
    "xiaoyi": "zh-CN-XiaoyiNeural",       # Female, lively
    "yunjian": "zh-CN-YunjianNeural",     # Male, confident
    "yunxi": "zh-CN-YunxiNeural",         # Male, cheerful
    "yunyang": "zh-CN-YunyangNeural",     # Male, professional
}

# Simple in-memory audio cache: (text, voice, rate) -> bytes
_audio_cache: dict[tuple, bytes] = {}
MAX_AUDIO_CACHE = 200


@app.get("/audio/pronounce")
async def pronounce_text(
    text: str = Query(..., max_length=500, description="Chinese text to pronounce"),
    speed: str = Query("medium", description="Speech speed: slow, medium, fast"),
    voice: str = Query("xiaoxiao", description="Voice name"),
):
    """Generate audio pronunciation for Chinese text using edge-tts."""
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    text = text.strip()[:500]  # Cap at 500 chars

    # Map speed to SSML rate string
    rate_map = {"slow": "-35%", "medium": "+0%", "fast": "+25%"}
    rate = rate_map.get(speed, "+0%")

    voice_id = CHINESE_VOICES.get(voice, CHINESE_VOICES["xiaoxiao"])
    cache_key = (text, voice_id, rate)

    # Return cached audio if available
    if cache_key in _audio_cache:
        return Response(content=_audio_cache[cache_key], media_type="audio/mpeg")

    try:
        import edge_tts

        communicate = edge_tts.Communicate(text, voice_id, rate=rate)
        audio_buffer = io.BytesIO()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_buffer.write(chunk["data"])

        audio_bytes = audio_buffer.getvalue()
        if not audio_bytes:
            raise HTTPException(status_code=500, detail="TTS returned empty audio")

        # Cache the result (evict oldest if cache is full)
        if len(_audio_cache) >= MAX_AUDIO_CACHE:
            oldest_key = next(iter(_audio_cache))
            del _audio_cache[oldest_key]
        _audio_cache[cache_key] = audio_bytes

        return Response(content=audio_bytes, media_type="audio/mpeg")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS error: {str(e)}")


@app.get("/audio/voices")
async def list_voices():
    """List available Chinese TTS voices."""
    return {
        "voices": [
            {"id": k, "name": v, "gender": "female" if "Xiao" in v else "male"}
            for k, v in CHINESE_VOICES.items()
        ],
        "speeds": ["slow", "medium", "fast"],
    }


# ─── Collaborative Annotation Endpoints ──────────────────────────────────────

@app.post("/annotations/sessions", response_model=AnnotationSession)
async def create_annotation_session(req: SessionCreate):
    """Create a new collaborative annotation session"""
    mgr = get_annotation_manager()
    session = await mgr.create_session(
        title=req.title,
        source_text=req.source_text,
        user_name=req.user_name,
    )
    return AnnotationSession(
        session_id=session["session_id"],
        title=session["title"],
        source_text=session["source_text"],
        created_at=session["created_at"],
        participants=session["participants"],
        annotation_count=0,
    )


@app.get("/annotations/sessions", response_model=SessionListResponse)
async def list_annotation_sessions():
    """List all annotation sessions"""
    mgr = get_annotation_manager()
    sessions = mgr.list_sessions()
    return SessionListResponse(
        sessions=[
            AnnotationSession(
                session_id=s["session_id"],
                title=s["title"],
                source_text=s["source_text"],
                created_at=s["created_at"],
                participants=s["participants"],
                annotation_count=s.get("annotation_count", 0),
            )
            for s in sessions
        ]
    )


@app.get("/annotations/sessions/{session_id}", response_model=AnnotationListResponse)
async def get_session_annotations(session_id: str):
    """Get all annotations for a session"""
    mgr = get_annotation_manager()
    session = mgr.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    annotations = mgr.get_annotations(session_id)
    return AnnotationListResponse(
        session_id=session_id,
        title=session["title"],
        source_text=session["source_text"],
        annotations=[Annotation(**a) for a in annotations],
        participants=session["participants"],
    )


@app.post("/annotations/sessions/{session_id}/annotate", response_model=Annotation)
async def add_annotation(session_id: str, req: AnnotationCreate):
    """Add an annotation to a session (broadcasts to WebSocket clients)"""
    mgr = get_annotation_manager()
    session = mgr.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Optional: get a quick AI insight for the selected text
    ai_insight = None
    if llm_client and req.selected_text.strip():
        try:
            model = os.getenv("LLM_MODEL", "gpt-4")
            chat = llm_client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a concise Chinese literature expert. "
                            "Given a short Chinese text selection, provide a ONE-sentence "
                            "cultural insight or translation in English."
                        ),
                    },
                    {"role": "user", "content": req.selected_text},
                ],
                max_tokens=120,
                timeout=15,
            )
            ai_insight = chat.choices[0].message.content.strip()
        except Exception as e:
            print(f"AI insight skipped: {e}")

    annotation = await mgr.add_annotation(
        session_id=session_id,
        user_name=req.user_name,
        text=req.text,
        start_offset=req.start_offset,
        end_offset=req.end_offset,
        selected_text=req.selected_text,
        note=req.note,
        color=req.color,
        ai_insight=ai_insight,
    )
    return Annotation(**annotation)


@app.put("/annotations/sessions/{session_id}/{annotation_id}", response_model=Annotation)
async def update_annotation(session_id: str, annotation_id: str, req: AnnotationUpdate):
    """Update an annotation note"""
    mgr = get_annotation_manager()
    result = await mgr.update_annotation(session_id, annotation_id, req.note)
    if not result:
        raise HTTPException(status_code=404, detail="Annotation not found")
    return Annotation(**result)


@app.delete("/annotations/sessions/{session_id}/{annotation_id}")
async def delete_annotation(session_id: str, annotation_id: str):
    """Delete an annotation"""
    mgr = get_annotation_manager()
    deleted = await mgr.delete_annotation(session_id, annotation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Annotation not found")
    return {"status": "deleted", "annotation_id": annotation_id}


@app.websocket("/ws/annotations/{session_id}")
async def annotation_websocket(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for real-time annotation sync.
    On connect: sends full current state.
    Broadcasts: annotation_added, annotation_updated, annotation_deleted events.
    """
    mgr = get_annotation_manager()
    session = mgr.get_session(session_id)
    if not session:
        await websocket.close(code=4004, reason="Session not found")
        return
    await mgr.connect(session_id, websocket)
    try:
        while True:
            # keep connection alive; handle incoming messages if needed
            data = await websocket.receive_text()
            # clients can send pings or annotation requests via WS too
            try:
                msg = json.loads(data)
                if msg.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
            except Exception:
                pass
    except WebSocketDisconnect:
        await mgr.disconnect(session_id, websocket)
    except Exception:
        await mgr.disconnect(session_id, websocket)


if __name__ == "__main__":
    import uvicorn
    
    # Get port from environment or use default
    port = int(os.getenv("PORT", 8001))
    host = os.getenv("HOST", "0.0.0.0")
    
    print(f"Starting CultureLens API server on {host}:{port}")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=False,
        log_level="info"
    )
