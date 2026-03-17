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
import logging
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
    TimelineResponse,
    PoetryAnalysisRequest,
    PoetryAnalysis,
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
    create_relationship_graph_agent,
    create_timeline_generator,
    create_poetry_analyzer
)
from annotations import get_annotation_manager
from utils.ner_engine import is_bert_available

logger = logging.getLogger(__name__)

# Global agent instances
cultural_decoder = None
subtext_analyzer = None
relationship_graph_agent = None
timeline_generator = None
poetry_analyzer = None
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
    
    global cultural_decoder, subtext_analyzer, relationship_graph_agent, timeline_generator, poetry_analyzer, vector_store
    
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
    timeline_generator = create_timeline_generator(llm_client=client)
    poetry_analyzer = create_poetry_analyzer(llm_client=client)
    print("All agents initialized")
    
    # Warm up NER engine (downloads model on first use)
    print("Initializing NER engine...")
    from utils.ner_engine import is_bert_available
    ner_mode = "BERT/RoBERTa" if is_bert_available() else "regex (install transformers + torch for BERT)"
    print(f"NER engine ready: {ner_mode}")
    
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
    allow_credentials=False,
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
            "/analyze/text": "Complete text analysis (cultural + subtext + relationships + timeline)",
            "/analyze/cultural": "Cultural decoding only",
            "/analyze/subtext": "Subtext analysis only",
            "/analyze/relationships": "Relationship graph only",
            "/analyze/timeline": "Historical timeline generation",
            "/analyze/poetry": "Classical poetry analysis (诗词)",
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
        "timeline_generator": "healthy" if timeline_generator else "not initialized",
        "poetry_analyzer": "healthy" if poetry_analyzer else "not initialized",
        "llm_client": "connected" if llm_client else "mock mode",
        "ner_engine": "bert" if is_bert_available() else "regex",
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
        # Run all four analyses in parallel using asyncio
        loop = asyncio.get_running_loop()
        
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
        
        timeline_task = loop.run_in_executor(None, lambda: timeline_generator.generate_timeline(
            text=request.text,
            context=request.context,
            hsk_level=request.hsk_level
        ))
        
        # return_exceptions=True: if one agent fails, others still return results
        results = await asyncio.gather(
            cultural_task, subtext_task, relationship_task, timeline_task,
            return_exceptions=True
        )
        
        cultural_explanation = results[0] if not isinstance(results[0], BaseException) else None
        subtext_result = results[1] if not isinstance(results[1], BaseException) else None
        relationship_result = results[2] if not isinstance(results[2], BaseException) else None
        timeline_result = results[3] if not isinstance(results[3], BaseException) else None
        
        # Log any individual agent failures
        for i, (name, res) in enumerate(zip(
            ["cultural", "subtext", "relationship", "timeline"], results
        )):
            if isinstance(res, BaseException):
                print(f"Warning: {name} agent failed: {res}")
        
        processing_time = (time.time() - start_time) * 1000
        
        return AnalysisResponse(
            cultural_explanation=cultural_explanation,
            subtext_analysis=subtext_result,
            relationship_graph=relationship_result,
            timeline=timeline_result,
            hsk_level=request.hsk_level,
            processing_time_ms=processing_time
        )
    
    except Exception as e:
        logger.exception("Full analysis failed")
        raise HTTPException(status_code=500, detail="Analysis error: please try again later")


@app.post("/analyze/cultural", response_model=CulturalExplanation)
async def analyze_cultural(request: TextAnalysisRequest):
    """Cultural decoding only."""
    try:
        loop = asyncio.get_running_loop()
        explanation = await loop.run_in_executor(None, lambda: cultural_decoder.decode(
            text=request.text,
            context=request.context,
            hsk_level=request.hsk_level
        ))
        return explanation
    
    except Exception as e:
        logger.exception("Cultural analysis failed")
        raise HTTPException(status_code=500, detail="Cultural analysis error: please try again later")


@app.post("/analyze/subtext", response_model=SubtextAnalysis)
async def analyze_subtext(request: SubtextRequest):
    """Subtext analysis only."""
    try:
        loop = asyncio.get_running_loop()
        analysis = await loop.run_in_executor(None, lambda: subtext_analyzer.analyze(
            text=request.text,
            speaker=request.speaker,
            context=request.context,
            hsk_level=request.hsk_level
        ))
        return analysis
    
    except Exception as e:
        logger.exception("Subtext analysis failed")
        raise HTTPException(status_code=500, detail="Subtext analysis error: please try again later")


@app.post("/analyze/relationships", response_model=RelationshipGraph)
async def analyze_relationships(request: RelationshipRequest):
    """Relationship graph generation only."""
    try:
        loop = asyncio.get_running_loop()
        graph = await loop.run_in_executor(None, lambda: relationship_graph_agent.generate_graph(
            text=request.text,
            context=request.context,
            existing_characters=request.existing_characters
        ))
        return graph
    
    except Exception as e:
        logger.exception("Relationship analysis failed")
        raise HTTPException(status_code=500, detail="Relationship analysis error: please try again later")


@app.post("/analyze/timeline", response_model=TimelineResponse)
async def analyze_timeline(request: TextAnalysisRequest):
    """Generate a historical timeline for the given text."""
    try:
        loop = asyncio.get_running_loop()
        timeline = await loop.run_in_executor(None, lambda: timeline_generator.generate_timeline(
            text=request.text,
            context=request.context,
            hsk_level=request.hsk_level
        ))
        return timeline

    except Exception as e:
        logger.exception("Timeline generation failed")
        raise HTTPException(status_code=500, detail="Timeline generation error: please try again later")


@app.post("/analyze/poetry", response_model=PoetryAnalysis)
async def analyze_poetry(request: PoetryAnalysisRequest):
    """Analyze a classical Chinese poem (诗词) with line-by-line breakdown."""
    try:
        loop = asyncio.get_running_loop()
        analysis = await loop.run_in_executor(None, lambda: poetry_analyzer.analyze(
            text=request.text,
            title=request.title,
            author=request.author,
            hsk_level=request.hsk_level
        ))
        return analysis

    except Exception as e:
        logger.exception("Poetry analysis failed")
        raise HTTPException(status_code=500, detail="Poetry analysis error: please try again later")


@app.get("/poems")
async def list_poems(
    search: str = "",
    author: str = "",
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    """List poems from the corpus with optional search/filter."""
    from pathlib import Path

    corpus_path = Path(__file__).resolve().parent.parent / "data" / "literature_corpus"
    poem_file = corpus_path / "tangshi_collection.json"

    if not poem_file.exists():
        raise HTTPException(status_code=503, detail="Poem corpus not found")

    try:
        with open(poem_file, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except Exception as e:
        logger.exception("Failed to load poem corpus")
        raise HTTPException(status_code=500, detail="Could not load poem corpus")

    # Extract clean poem text for each entry
    all_poems = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        title = item.get("title", "")
        author_name = item.get("author", "")
        content = item.get("content", "")

        # Strip "{title} {author} " prefix to get raw poem lines
        poem_text = content
        prefix = f"{title} {author_name} "
        if content.startswith(prefix):
            poem_text = content[len(prefix):]

        # Strip trailing form/keyword suffixes added during conversion
        for suffix in [
            "五言绝句", "七言绝句", "五言律诗", "七言律诗",
            "五言古诗", "七言古诗", "唐诗绝句", "唐诗律诗", "唐诗古诗", "唐诗",
        ]:
            if poem_text.endswith(f" {suffix}"):
                poem_text = poem_text[: -len(suffix) - 1]
                break

        all_poems.append({
            "title": title,
            "author": author_name,
            "source": item.get("source", ""),
            "dynasty": item.get("dynasty", ""),
            "themes": item.get("themes", ""),
            "poem_text": poem_text.strip(),
        })

    # Filter
    filtered = all_poems
    if search:
        filtered = [
            p for p in filtered
            if search in p["title"] or search in p["author"] or search in p["poem_text"]
        ]
    if author:
        filtered = [p for p in filtered if author in p["author"]]

    total = len(filtered)
    paginated = filtered[offset: offset + limit]

    return {"total": total, "poems": paginated, "offset": offset, "limit": limit}


@app.get("/stats")
async def get_stats():
    """Get system statistics"""
    try:
        from utils.ner_engine import is_bert_available
        doc_count = vector_store.count_documents() if vector_store else 0
        mgr = get_annotation_manager()

        return {
            "vector_store_documents": doc_count,
            "agents_active": all([cultural_decoder, subtext_analyzer, relationship_graph_agent, timeline_generator, poetry_analyzer]),
            "llm_mode": "connected" if llm_client else "mock",
            "ner_mode": "bert" if is_bert_available() else "regex",
            "annotation_sessions": len(await mgr.list_sessions()),
        }
    except Exception as e:
        logger.exception("Stats endpoint failed")
        raise HTTPException(status_code=500, detail="Could not retrieve system stats")


@app.post("/ner")
async def extract_named_entities(request: TextAnalysisRequest):
    """
    Extract named entities (persons, locations, organisations) from Chinese text
    using BERT/RoBERTa NER when available, with regex fallback.
    """
    from utils.ner_engine import extract_entities, is_bert_available
    loop = asyncio.get_running_loop()
    entities = await loop.run_in_executor(None, lambda: extract_entities(request.text))
    if request.context:
        ctx_entities = await loop.run_in_executor(None, lambda: extract_entities(request.context))
        # merge persons not already present
        existing_names = {p["name"] for p in entities["persons"]}
        for p in ctx_entities["persons"]:
            if p["name"] not in existing_names:
                entities["persons"].append(p)
    return {
        "engine": "bert" if is_bert_available() else "regex",
        **entities,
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
_audio_cache_lock = asyncio.Lock()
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
    async with _audio_cache_lock:
        if cache_key in _audio_cache:
            # Move to end for LRU behavior
            cached = _audio_cache.pop(cache_key)
            _audio_cache[cache_key] = cached
            return Response(content=cached, media_type="audio/mpeg")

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

        # Cache the result with lock (evict LRU if cache is full)
        async with _audio_cache_lock:
            if len(_audio_cache) >= MAX_AUDIO_CACHE:
                oldest_key = next(iter(_audio_cache))
                del _audio_cache[oldest_key]
            _audio_cache[cache_key] = audio_bytes

        return Response(content=audio_bytes, media_type="audio/mpeg")

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("TTS pronunciation failed")
        raise HTTPException(status_code=500, detail="TTS error: please try again later")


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
    sessions = await mgr.list_sessions()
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
    session = await mgr.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    annotations = await mgr.get_annotations(session_id)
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
    session = await mgr.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Optional: get a quick AI insight for the selected text
    ai_insight = None
    if llm_client and req.selected_text.strip():
        try:
            model = os.getenv("LLM_MODEL", "gpt-4")
            loop = asyncio.get_running_loop()
            chat = await loop.run_in_executor(None, lambda: llm_client.chat.completions.create(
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
            ))
            ai_insight = chat.choices[0].message.content.strip()
        except Exception as e:
            logger.warning("AI insight skipped: %s", e)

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
    session = await mgr.get_session(session_id)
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
            except json.JSONDecodeError:
                logger.debug("WebSocket received non-JSON message")
            except Exception:
                logger.debug("WebSocket message handling error", exc_info=True)
    except WebSocketDisconnect:
        await mgr.disconnect(session_id, websocket)
    except Exception:
        await mgr.disconnect(session_id, websocket)
