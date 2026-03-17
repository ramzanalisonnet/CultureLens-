"""
API Models and Schemas for CultureLens
Defines request/response models for all endpoints
"""

from pydantic import BaseModel, Field, model_validator
from typing import List, Optional, Dict
from enum import Enum


class HSKLevel(str, Enum):
    """HSK proficiency levels"""
    HSK1 = "HSK1"
    HSK2 = "HSK2"
    HSK3 = "HSK3"
    HSK4 = "HSK4"
    HSK5 = "HSK5"
    HSK6 = "HSK6"


class TextAnalysisRequest(BaseModel):
    """Request model for text analysis"""
    text: str = Field(..., description="Selected Chinese text to analyze")
    context: Optional[str] = Field(None, description="Surrounding context (±500 chars)")
    hsk_level: HSKLevel = Field(HSKLevel.HSK3, description="User's HSK proficiency level")
    
    model_config = {
        "json_schema_extra": {
            "examples": [{
                "text": "指鹿为马",
                "context": "赵高欲为乱，恐群臣不听，乃先设验，持鹿献于二世，曰：'马也。'二世笑曰：'丞相误邪？谓鹿为马。'",
                "hsk_level": "HSK4"
            }]
        }
    }


class CulturalExplanation(BaseModel):
    """Cultural decoding output"""
    literal: str = Field(..., description="Word-by-word literal translation")
    cultural_meaning: str = Field(..., description="Cultural and symbolic meaning")
    historical_background: Optional[str] = Field(None, description="Historical origin and context")
    western_analogy: str = Field(..., description="Cross-cultural analogy or equivalent concept")
    modern_usage: Optional[str] = Field(None, description="How it's used in modern context")
    difficulty_adapted: bool = Field(True, description="Whether explanation was adapted to HSK level")


class SubtextAnalysis(BaseModel):
    """Subtext and emotional analysis output"""
    surface_meaning: str = Field(..., description="What is explicitly said")
    implied_meaning: str = Field(..., description="What is actually meant")
    emotional_tone: str = Field(..., description="Emotional label: affectionate, sarcastic, manipulative, etc.")
    hidden_intention: Optional[str] = Field(None, description="Hidden motive or purpose")
    why_indirect: str = Field(..., description="Cultural reason for indirectness")


class Relationship(BaseModel):
    """Character relationship"""
    source: str = Field(..., description="Character name (source)")
    target: str = Field(..., description="Character name (target)")
    relationship_type: str = Field(..., description="Type: friend, enemy, lover, alliance, conflict, family")
    sentiment: str = Field(..., description="Sentiment: positive, negative, neutral, complex")
    strength: float = Field(..., ge=0.0, le=1.0, description="Relationship strength (0-1)")
    description: Optional[str] = Field(None, description="Brief description of relationship")


class RelationshipGraph(BaseModel):
    """Relationship graph output"""
    characters: List[str] = Field(..., description="List of extracted character names")
    relationships: List[Relationship] = Field(..., description="Character relationships")
    graph_json: Dict = Field(..., description="D3.js compatible graph structure")


class TimelineEvent(BaseModel):
    """A single historical event on the timeline"""
    year: str = Field(..., description="Year or period string (e.g., '210 BCE', 'Late Eastern Han')")
    year_numeric: int = Field(..., description="Numeric year for ordering (negative = BCE)")
    title: str = Field(..., description="Short event title")
    description: str = Field(..., description="Event description adapted to HSK level")
    category: str = Field("event", description="Category: origin, context, consequence, related")
    significance: str = Field("medium", description="Significance level: high, medium, low")
    source: Optional[str] = Field(None, description="Literary or historical source")


class TimelineResponse(BaseModel):
    """Timeline visualization data"""
    title: str = Field(..., description="Timeline title")
    dynasty: Optional[str] = Field(None, description="Primary dynasty/period")
    events: List[TimelineEvent] = Field(..., description="Ordered list of timeline events")
    time_span: Optional[str] = Field(None, description="Human-readable time span")


# ─── Classical Poetry Models ─────────────────────────────────────────────────

class PoetryLine(BaseModel):
    """A single line of poetry with analysis"""
    original: str = Field(..., description="Original Chinese text of the line")
    pinyin: str = Field(..., description="Pinyin romanization")
    translation: str = Field(..., description="English translation")
    tonal_pattern: Optional[str] = Field(None, description="Tonal pattern (平仄)")
    notes: Optional[str] = Field(None, description="Annotations for literary devices, allusions, etc.")


class PoetryAnalysisRequest(BaseModel):
    """Request for classical poetry analysis"""
    text: str = Field(..., description="Full poem text (classical Chinese)")
    title: Optional[str] = Field(None, description="Poem title (if known)")
    author: Optional[str] = Field(None, description="Poet name (if known)")
    hsk_level: HSKLevel = Field(HSKLevel.HSK3, description="User's HSK proficiency level")

    model_config = {
        "json_schema_extra": {
            "examples": [{
                "text": "白日依山尽，黄河入海流。欲穷千里目，更上一层楼。",
                "title": "登鹳雀楼",
                "author": "王之涣",
                "hsk_level": "HSK4"
            }]
        }
    }


class PoetryAnalysis(BaseModel):
    """Complete poetry analysis response"""
    title: str = Field(..., description="Poem title")
    author: str = Field(..., description="Poet name")
    dynasty: str = Field(..., description="Dynasty/period")
    form: str = Field(..., description="Poetry form (e.g., 五言绝句, 七言律诗, 词)")
    lines: List[PoetryLine] = Field(..., description="Line-by-line analysis")
    rhyme_scheme: Optional[str] = Field(None, description="Rhyme scheme description")
    literary_devices: List[str] = Field(default_factory=list, description="Literary devices used (parallelism, allusion, etc.)")
    theme: str = Field(..., description="Central theme / emotional core")
    cultural_context: str = Field(..., description="Historical and cultural context of the poem")
    appreciation: str = Field(..., description="Overall appreciation / why this poem is significant")
    related_poems: Optional[List[str]] = Field(None, description="Related poems for further study")


class AnalysisResponse(BaseModel):
    """Combined analysis response"""
    cultural_explanation: Optional[CulturalExplanation] = None
    subtext_analysis: Optional[SubtextAnalysis] = None
    relationship_graph: Optional[RelationshipGraph] = None
    timeline: Optional[TimelineResponse] = None
    hsk_level: HSKLevel
    processing_time_ms: float


class SubtextRequest(BaseModel):
    """Request for subtext analysis specifically"""
    text: str = Field(..., description="Dialogue or text to analyze for subtext")
    speaker: Optional[str] = Field(None, description="Character speaking")
    context: Optional[str] = Field(None, description="Scene context")
    hsk_level: HSKLevel = Field(HSKLevel.HSK3)


class RelationshipRequest(BaseModel):
    """Request for relationship graph generation"""
    text: str = Field(..., description="Text passage containing character interactions")
    context: Optional[str] = Field(None, description="Broader story context")
    existing_characters: Optional[List[str]] = Field(None, description="Known characters to focus on")


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    version: str
    components: Dict[str, str]


# ─── Collaborative Annotation Models ─────────────────────────────────────────

class AnnotationCreate(BaseModel):
    """Request to create a new annotation"""
    session_id: str = Field(..., description="Shared session ID for collaboration")
    user_name: str = Field(..., description="Display name of the annotator")
    text: str = Field(..., description="The full source text being annotated")
    start_offset: int = Field(..., ge=0, description="Start character offset of selected span")
    end_offset: int = Field(..., ge=0, description="End character offset of selected span")
    selected_text: str = Field(..., description="The highlighted text span")
    note: str = Field(..., description="The annotation note / comment")
    color: str = Field("#ffeb3b", description="Highlight color hex code", pattern=r"^#[0-9a-fA-F]{6}$")

    @model_validator(mode="after")
    def validate_offsets(self):
        if self.end_offset <= self.start_offset:
            raise ValueError("end_offset must be greater than start_offset")
        return self


class Annotation(BaseModel):
    """A single annotation with metadata"""
    id: str = Field(..., description="Unique annotation ID")
    session_id: str
    user_name: str
    text: str
    start_offset: int
    end_offset: int
    selected_text: str
    note: str
    color: str
    created_at: str = Field(..., description="ISO 8601 timestamp")
    ai_insight: Optional[str] = Field(None, description="Optional AI-generated cultural insight for the selection")


class AnnotationSession(BaseModel):
    """A collaborative annotation session"""
    session_id: str
    title: str
    source_text: str
    created_at: str
    participants: List[str]
    annotation_count: int


class SessionCreate(BaseModel):
    """Request to create a new annotation session"""
    title: str = Field(..., description="Session title (e.g., 'Chapter 1 of Dream of the Red Chamber')")
    source_text: str = Field(..., description="The full Chinese text to annotate collaboratively")
    user_name: str = Field(..., description="Name of the session creator")


class AnnotationUpdate(BaseModel):
    """Request to update an annotation's note"""
    note: str = Field(..., description="Updated annotation note")


class SessionListResponse(BaseModel):
    """Response with list of available sessions"""
    sessions: List[AnnotationSession]


class AnnotationListResponse(BaseModel):
    """Response with annotations for a session"""
    session_id: str
    title: str
    source_text: str
    annotations: List[Annotation]
    participants: List[str]
