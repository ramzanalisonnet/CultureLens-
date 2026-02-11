"""
Cultural Decoder Agent for CultureLens
Decodes cultural meanings, historical backgrounds, and creates cross-cultural analogies
"""

import json
from pathlib import Path
from typing import Optional, Dict
import os

from schemas.api_models import CulturalExplanation, HSKLevel
from rag.vector_store import get_vector_store
from agents.persona_config import get_agent_config, get_hsk_instruction


class CulturalDecoderAgent:
    """
    Agent that decodes cultural meanings and provides cross-cultural context
    
    Uses Chain-of-Thought reasoning:
    1. Perception: Understand the text and context
    2. Retrieval: Get relevant cultural/historical background from RAG
    3. Reasoning: Synthesize cultural meaning and analogies
    4. Generation: Produce structured explanation adapted to HSK level
    """
    
    def __init__(self, llm_client=None):
        """
        Initialize Cultural Decoder Agent
        
        Args:
            llm_client: LLM client (OpenAI compatible API)
        """
        self.llm_client = llm_client
        self.vector_store = get_vector_store()
        self.config = get_agent_config("cultural_decoder")
        
        # Load prompt template
        self.prompt_template = self._load_prompt_template()
    
    def _load_prompt_template(self) -> str:
        """Load cultural prompt template"""
        current_file = Path(__file__).resolve()
        prompts_dir = current_file.parent.parent / "prompts"
        prompt_file = prompts_dir / "cultural_prompt.txt"
        
        if prompt_file.exists():
            with open(prompt_file, "r", encoding="utf-8") as f:
                return f.read()
        else:
            # Fallback prompt
            return self._get_fallback_prompt()
    
    def _get_fallback_prompt(self) -> str:
        """Fallback prompt if template file not found"""
        return """Analyze this Chinese text and provide:
1. Literal meaning
2. Cultural symbolism
3. Historical background
4. Western analogy
5. Modern usage

Text: {text}
Context: {context}
HSK Level: {hsk_level}"""
    
    def decode(
        self, 
        text: str, 
        context: Optional[str] = None, 
        hsk_level: HSKLevel = HSKLevel.HSK3
    ) -> CulturalExplanation:
        """
        Decode cultural meaning of Chinese text
        
        Args:
            text: Chinese text to decode
            context: Surrounding context
            hsk_level: User's HSK proficiency level
        
        Returns:
            CulturalExplanation object
        """
        # Step 1: Perception - understand what we're analyzing
        if not context:
            context = text
        
        # Step 2: Retrieval - get relevant cultural background from RAG
        rag_results = self._retrieve_cultural_context(text)
        rag_context = self._format_rag_results(rag_results)
        
        # Step 3: Reasoning & Generation - synthesize explanation
        explanation = self._generate_explanation(text, context, rag_context, hsk_level)
        
        return explanation
    
    def _retrieve_cultural_context(self, text: str, n_results: int = 3) -> list:
        """
        Retrieve relevant cultural context from vector store
        
        Args:
            text: Text to find context for
            n_results: Number of results to retrieve
        
        Returns:
            List of relevant documents
        """
        try:
            results = self.vector_store.get_cultural_context(text, n_results=n_results)
            return results
        except Exception as e:
            print(f"RAG retrieval error: {e}")
            return []
    
    def _format_rag_results(self, results: list) -> str:
        """Format RAG results for prompt inclusion"""
        if not results:
            return "No additional context available."
        
        formatted = "=== RELEVANT CULTURAL BACKGROUND ===\n"
        for i, result in enumerate(results, 1):
            content = result.get("content", "")
            metadata = result.get("metadata", {})
            source = metadata.get("source", "Unknown")
            
            formatted += f"\n[Source {i}: {source}]\n{content}\n"
        
        return formatted
    
    def _generate_explanation(
        self,
        text: str,
        context: str,
        rag_context: str,
        hsk_level: HSKLevel
    ) -> CulturalExplanation:
        """
        Generate cultural explanation using LLM
        
        Args:
            text: Text to explain
            context: Surrounding context
            rag_context: Retrieved cultural background
            hsk_level: HSK level for adaptation
        
        Returns:
            CulturalExplanation object
        """
        try:
            # Build prompt
            hsk_instruction = get_hsk_instruction(hsk_level.value)
            
            # Use safer string replacement instead of .format() to avoid issues with JSON in template
            prompt = self.prompt_template.replace("{text}", text)
            prompt = prompt.replace("{context}", context)
            prompt = prompt.replace("{hsk_level}", hsk_level.value)
            
            # Add RAG context
            prompt = f"{prompt}\n\n{rag_context}\n\n{hsk_instruction}"
            
            # Call LLM
            if self.llm_client:
                response = self._call_llm(prompt)
                print(f"LLM Response received, length: {len(response) if response else 0}")
                explanation_data = self._parse_llm_response(response, text, hsk_level)
                print(f"Parsed data keys: {list(explanation_data.keys()) if isinstance(explanation_data, dict) else 'Not a dict!'}")
            else:
                # Mock response for testing
                explanation_data = self._generate_mock_explanation(text, hsk_level)
            
            # Ensure required fields exist
            if not isinstance(explanation_data, dict):
                raise ValueError(f"explanation_data is not a dict: {type(explanation_data)}")
            
            # Validate all required fields are present
            required_fields = ["literal", "cultural_meaning", "western_analogy"]
            for field in required_fields:
                if field not in explanation_data:
                    print(f"Warning: Missing required field '{field}', adding default")
                    explanation_data[field] = f"[Mock data for {field}]"
            
            print(f"Creating CulturalExplanation with data: {list(explanation_data.keys())}")
                
            # Create CulturalExplanation object
            result = CulturalExplanation(
                literal=explanation_data.get("literal", ""),
                cultural_meaning=explanation_data.get("cultural_meaning", ""),
                historical_background=explanation_data.get("historical_background"),
                western_analogy=explanation_data.get("western_analogy", ""),
                modern_usage=explanation_data.get("modern_usage"),
                difficulty_adapted=True
            )
            print(f"Successfully created CulturalExplanation")
            return result
            
        except Exception as e:
            print(f"Error in _generate_explanation: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def _call_llm(self, prompt: str) -> str:
        """
        Call LLM API
        
        Args:
            prompt: Prompt text
        
        Returns:
            LLM response text
        """
        try:
            response = self.llm_client.chat.completions.create(
                model=os.getenv("LLM_MODEL", "gpt-4"),
                messages=[
                    {"role": "system", "content": self.config["system_prompt"]},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.config["temperature"],
                max_tokens=self.config["max_tokens"]
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"LLM API error: {e}")
            return ""
    
    def _parse_llm_response(self, response: str, text: str = "", hsk_level: HSKLevel = HSKLevel.HSK1) -> Dict:
        """
        Parse LLM response into structured data
        
        Args:
            response: LLM response text
        
        Returns:
            Dictionary with explanation fields
        """
        # Try to parse as JSON
        try:
            # Look for JSON block in response
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start != -1 and json_end > json_start:
                json_str = response[json_start:json_end]
                parsed = json.loads(json_str)
                # Verify it's a dictionary
                if isinstance(parsed, dict):
                    return parsed
                print(f"Warning: Parsed JSON is not a dictionary: {type(parsed)}")
        except json.JSONDecodeError as e:
            print(f"JSON parsing error: {e}")
            print(f"Response excerpt: {response[:200]}")
        except Exception as e:
            print(f"Unexpected parsing error: {e}")
        
        # Fallback: parse by section headers
        data = {}
        
        sections = {
            "literal": ["literal", "literal meaning", "字面意思"],
            "cultural_meaning": ["cultural meaning", "cultural symbolism", "文化意义"],
            "historical_background": ["historical background", "historical", "历史背景"],
            "western_analogy": ["western analogy", "analogy", "类比"],
            "modern_usage": ["modern usage", "modern", "现代用法"]
        }
        
        for key, keywords in sections.items():
            for keyword in keywords:
                pattern = f"{keyword}:"
                if pattern.lower() in response.lower():
                    start = response.lower().find(pattern.lower()) + len(pattern)
                    # Find next section or end
                    end = len(response)
                    for other_key, other_keywords in sections.items():
                        if other_key != key:
                            for other_keyword in other_keywords:
                                other_pos = response.lower().find(f"{other_keyword}:", start)
                                if other_pos != -1 and other_pos < end:
                                    end = other_pos
                    
                    data[key] = response[start:end].strip()
                    break
        
        # Ensure all required fields have at least empty strings
        if not data:
            print(f"Warning: Could not parse response. Using mock fallback.")
            # Use the mock explanation generator as fallback
            data = self._generate_mock_explanation(text, hsk_level)
        
        return data
    
    def _generate_mock_explanation(self, text: str, hsk_level: HSKLevel) -> Dict:
        """
        Generate mock explanation for testing (when no LLM available)
        
        Args:
            text: Text to explain
            hsk_level: HSK level
        
        Returns:
            Mock explanation dictionary
        """
        # Special handling for common examples
        if "指鹿为马" in text:
            return {
                "literal": "Point at a deer and call it a horse",
                "cultural_meaning": "This idiom means to deliberately misrepresent facts, calling black white, or forcing people to accept obvious falsehoods. It represents the abuse of power to manipulate reality and test loyalty.",
                "historical_background": "From the Records of the Grand Historian (史记). In 210 BCE, the powerful eunuch Zhao Gao brought a deer to the Second Emperor of Qin and called it a horse. When courtiers truthfully said it was a deer, Zhao Gao marked them as disloyal and later eliminated them. This was his way of testing who would blindly follow him.",
                "western_analogy": "Similar to 'gaslighting' in modern psychology - manipulating someone into doubting their own perception of reality. Also comparable to George Orwell's '1984': 'The Party told you to reject the evidence of your eyes and ears.' It's about forcing people to accept lies through power and intimidation.",
                "modern_usage": "Today, Chinese speakers use this idiom to criticize political manipulation, corporate doublespeak, or any situation where powerful people force others to accept obvious falsehoods. Example: '这不是指鹿为马吗？' (Isn't this calling a deer a horse?) when someone distorts clear facts."
            }
        elif "金盆洗手" in text:
            return {
                "literal": "Wash hands in a golden basin",
                "cultural_meaning": "This phrase means to retire from a dangerous or violent profession, especially from the martial arts world (江湖) or criminal life. It symbolizes a ceremonial, public commitment to leave that life behind forever.",
                "historical_background": "In ancient wuxia culture, warriors would hold a ceremony where they literally washed their hands in a golden basin filled with water, symbolically washing away their violent past. This public ritual made their retirement official and honorable.",
                "western_analogy": "Similar to 'hanging up one's guns' in Western movies, or a gangster 'going straight.' Like Michael Corleone trying to make the family business legitimate in The Godfather.",
                "modern_usage": "Often used when someone quits a risky or morally questionable profession. Can be serious or humorous. Example: A stock trader quitting after a big win might joke: '我要金盆洗手了' (I'm washing my hands of this)."
            }
        
        # Generic mock explanation for other texts
        return {
            "literal": f"Word-by-word translation: '{text}' refers to the individual characters and their direct meanings",
            "cultural_meaning": f"This phrase '{text}' carries deeper cultural significance in Chinese literature. It reflects traditional values, social hierarchies, and philosophical concepts that may not be immediately apparent to non-native speakers. The expression connects to broader themes in Chinese culture about relationships, morality, and social harmony.",
            "historical_background": f"This expression has roots in classical Chinese literature and historical texts. Such phrases often originate from famous literary works, historical events, or philosophical teachings that Chinese readers recognize but may require explanation for international learners.",
            "western_analogy": f"To help Western readers understand '{text}', think of similar concepts like classical literary references, historical allusions, or cultural metaphors that carry meaning beyond their literal words. Just as English speakers reference Shakespeare or the Bible, Chinese culture has its own rich tapestry of literary and historical references.",
            "modern_usage": f"In modern Chinese, expressions like '{text}' continue to be used in both formal and informal contexts. They appear in news articles, literature, daily conversation, and social media, though sometimes adapted for contemporary situations. Understanding these phrases helps grasp the full meaning and emotional tone of modern Chinese communication."
        }


def create_cultural_decoder(llm_client=None) -> CulturalDecoderAgent:
    """
    Factory function to create Cultural Decoder Agent
    
    Args:
        llm_client: Optional LLM client
    
    Returns:
        CulturalDecoderAgent instance
    """
    return CulturalDecoderAgent(llm_client=llm_client)
