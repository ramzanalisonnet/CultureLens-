"""
Subtext Analyzer Agent for CultureLens
Analyzes hidden meanings, emotional subtext, and indirect communication
"""

import json
from pathlib import Path
from typing import Optional, Dict
import os

from schemas.api_models import SubtextAnalysis, HSKLevel
from rag.vector_store import get_vector_store
from agents.persona_config import get_agent_config, get_hsk_instruction


class SubtextAnalyzerAgent:
    """
    Agent that analyzes emotional subtext and hidden intentions in dialogue
    
    Specializes in:
    - Detecting implicit meanings
    - Identifying emotional tones
    - Explaining cultural reasons for indirection
    - Revealing hidden intentions
    """
    
    def __init__(self, llm_client=None):
        """Initialize Subtext Analyzer Agent."""
        self.llm_client = llm_client
        self.vector_store = get_vector_store()
        self.config = get_agent_config("subtext_analyzer")
        
        # Load prompt template
        self.prompt_template = self._load_prompt_template()
    
    def _load_prompt_template(self) -> str:
        """Load subtext prompt template"""
        current_file = Path(__file__).resolve()
        prompts_dir = current_file.parent.parent / "prompts"
        prompt_file = prompts_dir / "subtext_prompt.txt"
        
        if prompt_file.exists():
            with open(prompt_file, "r", encoding="utf-8") as f:
                return f.read()
        else:
            return self._get_fallback_prompt()
    
    def _get_fallback_prompt(self) -> str:
        """Fallback prompt if template file not found"""
        return """Analyze the subtext and hidden meaning in this Chinese text:

Text: {text}
Speaker: {speaker}
Context: {context}

Provide:
1. Surface meaning (what is literally said)
2. Implied meaning (what is actually meant)
3. Emotional tone
4. Hidden intention
5. Why it's said indirectly (cultural reason)"""
    
    def analyze(
        self,
        text: str,
        speaker: Optional[str] = None,
        context: Optional[str] = None,
        hsk_level: HSKLevel = HSKLevel.HSK3
    ) -> SubtextAnalysis:
        """Analyze subtext and hidden meanings."""
        # Step 1: Perception - understand the dialogue/text
        if not context:
            context = "No additional context provided."
        
        if not speaker:
            speaker = "Unknown speaker"
        
        # Step 2: Retrieval - get cultural context about communication patterns
        rag_results = self._retrieve_communication_context(text)
        rag_context = self._format_rag_results(rag_results)
        
        # Step 3: Reasoning & Generation - analyze subtext
        analysis = self._generate_analysis(text, speaker, context, rag_context, hsk_level)
        
        return analysis
    
    def _retrieve_communication_context(self, text: str, n_results: int = 2) -> list:
        """Retrieve relevant context about communication patterns."""
        try:
            # Search for cultural concepts related to indirect communication
            results = self.vector_store.search(
                f"{text} 含蓄 面子 沟通",
                n_results=n_results
            )
            return results
        except Exception as e:
            print(f"RAG retrieval error: {e}")
            return []
    
    def _format_rag_results(self, results: list) -> str:
        """Format RAG results for prompt"""
        if not results:
            return "No additional context available."
        
        formatted = "=== CULTURAL COMMUNICATION CONTEXT ===\n"
        for i, result in enumerate(results, 1):
            content = result.get("content", "")
            formatted += f"\n[Context {i}]\n{content}\n"
        
        return formatted
    
    def _generate_analysis(
        self,
        text: str,
        speaker: str,
        context: str,
        rag_context: str,
        hsk_level: HSKLevel
    ) -> SubtextAnalysis:
        """Generate subtext analysis using LLM."""
        # Build prompt
        hsk_instruction = get_hsk_instruction(hsk_level.value)
        
        # Use safe string replacement to avoid cross-contamination
        # (e.g. if text contains "{speaker}")
        prompt = self.prompt_template
        replacements = {
            "{text}": text,
            "{speaker}": speaker,
            "{context}": context,
        }
        for placeholder, value in replacements.items():
            prompt = prompt.replace(placeholder, value)
        
        prompt = f"{prompt}\n\n{rag_context}\n\n{hsk_instruction}"
        
        # Call LLM
        if self.llm_client:
            response = self._call_llm(prompt)
            analysis_data = self._parse_llm_response(response, text)
        else:
            # Mock response for testing
            analysis_data = self._generate_mock_analysis(text)
        
        # Create SubtextAnalysis object
        try:
            return SubtextAnalysis(
                surface_meaning=analysis_data.get("surface_meaning", text),
                implied_meaning=analysis_data.get("implied_meaning", ""),
                emotional_tone=analysis_data.get("emotional_tone", "neutral"),
                hidden_intention=analysis_data.get("hidden_intention"),
                why_indirect=analysis_data.get("why_indirect", "Cultural preference for indirect communication")
            )
        except Exception as e:
            print(f"Error creating SubtextAnalysis: {e}")
            mock = self._generate_mock_analysis(text)
            return SubtextAnalysis(
                surface_meaning=mock.get("surface_meaning", text),
                implied_meaning=mock.get("implied_meaning", ""),
                emotional_tone=mock.get("emotional_tone", "neutral"),
                hidden_intention=mock.get("hidden_intention"),
                why_indirect=mock.get("why_indirect", "Cultural preference for indirect communication")
            )
    
    def _call_llm(self, prompt: str) -> str:
        """Call LLM API"""
        try:
            response = self.llm_client.chat.completions.create(
                model=os.getenv("LLM_MODEL", "gpt-4"),
                messages=[
                    {"role": "system", "content": self.config["system_prompt"]},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.config["temperature"],
                max_tokens=self.config["max_tokens"],
                timeout=90
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"LLM API error: {e}")
            return ""
    
    def _parse_llm_response(self, response: str, text: str = "") -> Dict:
        """Parse LLM response into structured data"""
        if not response or not response.strip():
            print("Warning: Empty LLM response, using mock fallback.")
            return self._generate_mock_analysis(text)
        
        # Try JSON parsing
        try:
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start != -1 and json_end > json_start:
                json_str = response[json_start:json_end]
                parsed = json.loads(json_str)
                if isinstance(parsed, dict) and parsed:
                    return parsed
        except (json.JSONDecodeError, ValueError) as e:
            print(f"JSON parsing error in subtext analyzer: {e}")
        
        # Fallback: section-based parsing
        data = {}
        
        sections = {
            "surface_meaning": ["surface meaning", "surface", "explicit"],
            "implied_meaning": ["implied meaning", "implied", "actually means"],
            "emotional_tone": ["emotional tone", "emotion", "tone"],
            "hidden_intention": ["hidden intention", "intention", "motive"],
            "why_indirect": ["why indirect", "cultural reason", "indirection"]
        }
        
        for key, keywords in sections.items():
            for keyword in keywords:
                pattern = f"{keyword}:"
                if pattern.lower() in response.lower():
                    start = response.lower().find(pattern.lower()) + len(pattern)
                    end = len(response)
                    for other_key, other_keywords in sections.items():
                        if other_key != key:
                            for other_keyword in other_keywords:
                                other_pos = response.lower().find(f"{other_keyword}:", start)
                                if other_pos != -1 and other_pos < end:
                                    end = other_pos
                    
                    data[key] = response[start:end].strip()
                    break
        
        # If parsing found nothing useful, fall back to mock
        if not data:
            print("Warning: Could not parse subtext response. Using mock fallback.")
            return self._generate_mock_analysis(text)
        
        return data
    
    def _generate_mock_analysis(self, text: str) -> Dict:
        """Generate mock analysis for testing"""
        
        # Special handling for common examples
        if "气色不好" in text or "没睡好" in text:
            return {
                "surface_meaning": "You don't look well today. You probably didn't sleep well last night.",
                "implied_meaning": "I know you were up late doing something. I'm aware of what you're doing and I'm subtly letting you know I'm watching.",
                "emotional_tone": "passive-aggressive - concern mixed with jealousy and judgment",
                "hidden_intention": "To make the listener feel guilty or uncomfortable while maintaining a facade of caring. The speaker wants to assert dominance or expose behavior without direct confrontation.",
                "why_indirect": "Direct accusation would damage the speaker's image of virtue and propriety. In Chinese culture, especially in classical literature like Dream of the Red Chamber (红楼梦), women navigate complex social hierarchies through subtle verbal sparring. Indirect criticism preserves face while still delivering the message."
            }
        
        # Generic mock analysis
        return {
            "surface_meaning": f"On the surface, the text says: '{text[:100]}...' This is the literal, explicit meaning of the words.",
            "implied_meaning": "There are layers of meaning beneath the surface words. The speaker may be expressing emotion, social positioning, or hidden intent that cannot be stated directly. Chinese communication often relies on context, tone, and cultural understanding to convey the real message.",
            "emotional_tone": "complex - likely a mix of formal politeness with underlying emotion such as concern, jealousy, affection, or strategic positioning",
            "hidden_intention": "The speaker aims to communicate their true feelings, establish social hierarchy, or influence behavior while maintaining proper decorum and social propriety. The indirect approach allows plausible deniability.",
            "why_indirect": "Chinese culture highly values indirect communication to preserve harmony (和谐), face (面子), and proper social relationships. Direct statements about sensitive topics can be seen as rude, confrontational, or socially destructive, especially in hierarchical relationships like family, court, or romantic triangles."
        }


def create_subtext_analyzer(llm_client=None) -> SubtextAnalyzerAgent:
    """Factory function to create Subtext Analyzer Agent."""
    return SubtextAnalyzerAgent(llm_client=llm_client)
