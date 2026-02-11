"""
Text Processing Utilities for CultureLens
"""

import re
from typing import List, Tuple, Optional


def extract_context_window(full_text: str, selected_text: str, window_size: int = 500) -> str:
    """
    Extract surrounding context for selected text
    
    Args:
        full_text: Full document text
        selected_text: User-selected text portion
        window_size: Number of characters before and after (default 500)
    
    Returns:
        Context string with selected text in the middle
    """
    if not full_text or not selected_text:
        return selected_text or ""
    
    # Find the selected text in full text
    start_pos = full_text.find(selected_text)
    
    if start_pos == -1:
        # Selected text not found, return as is
        return selected_text
    
    # Calculate context boundaries
    context_start = max(0, start_pos - window_size)
    context_end = min(len(full_text), start_pos + len(selected_text) + window_size)
    
    # Extract context
    context = full_text[context_start:context_end]
    
    # Add ellipsis if truncated
    if context_start > 0:
        context = "..." + context
    if context_end < len(full_text):
        context = context + "..."
    
    return context


def detect_idioms(text: str) -> List[str]:
    """
    Detect Chinese idioms (成语) in text
    Most idioms are 4 characters, but some are longer
    
    Args:
        text: Chinese text to analyze
    
    Returns:
        List of potential idioms
    """
    # Common idiom patterns (simplified detection)
    idioms = []
    
    # Match 4-character patterns (most common idiom length)
    four_char_pattern = r'[\u4e00-\u9fff]{4}'
    matches = re.findall(four_char_pattern, text)
    
    # Filter common 4-character patterns that are likely idioms
    # In production, use a dictionary lookup
    for match in matches:
        if is_potential_idiom(match):
            idioms.append(match)
    
    return idioms


def is_potential_idiom(text: str) -> bool:
    """
    Check if text is potentially an idiom
    (Simplified heuristic)
    
    Args:
        text: Text to check
    
    Returns:
        True if likely an idiom
    """
    if len(text) != 4:
        return False
    
    # Check if all characters are Chinese
    if not all('\u4e00' <= char <= '\u9fff' for char in text):
        return False
    
    # In production, check against idiom dictionary
    # For now, accept all 4-character Chinese phrases
    return True


def extract_dialogue(text: str) -> List[Tuple[str, str]]:
    """
    Extract dialogue from classical Chinese text
    
    Args:
        text: Text containing dialogue
    
    Returns:
        List of (speaker, dialogue) tuples
    """
    dialogues = []
    
    # Pattern 1: "某某曰：「...」" or "某某说："...""
    pattern1 = r'([^，。！？：]{1,10})[曰说道][:：][\「""]([^」""]*)[\」""]'
    matches1 = re.findall(pattern1, text)
    dialogues.extend(matches1)
    
    # Pattern 2: "某某道："..."" (红楼梦 style)
    pattern2 = r'([^，。！？]{1,10})道："([^"]*)"'
    matches2 = re.findall(pattern2, text)
    dialogues.extend(matches2)
    
    return dialogues


def extract_characters(text: str) -> List[str]:
    """
    Extract character names from text (simplified)
    
    Args:
        text: Chinese text
    
    Returns:
        List of potential character names
    """
    # This is a simplified version
    # In production, use proper NER (Named Entity Recognition)
    
    characters = []
    
    # Common patterns for character names
    # Pattern 1: 2-3 character names before action verbs
    pattern1 = r'([^，。！？]{2,3})[曰说道见听想笑哭走来去]'
    matches1 = re.findall(pattern1, text)
    characters.extend(matches1)
    
    # Pattern 2: Names with common surnames
    common_surnames = ['贾', '林', '薛', '王', '刘', '关', '张', '赵', '孙', '周']
    for surname in common_surnames:
        pattern = f'{surname}[^，。！？]{1,2}'
        matches = re.findall(pattern, text)
        characters.extend(matches)
    
    # Remove duplicates and clean
    characters = list(set(characters))
    characters = [c.strip() for c in characters if len(c) >= 2]
    
    return characters


def simplify_for_hsk_level(text: str, hsk_level: str) -> str:
    """
    Simplify text explanation based on HSK level
    
    Args:
        text: Original text to simplify
        hsk_level: HSK level (HSK1-HSK6)
    
    Returns:
        Simplified text (This is a placeholder - real implementation would use LLM)
    """
    # This is a placeholder
    # In production, use LLM to actually simplify the text
    
    level_map = {
        "HSK1": "very simple",
        "HSK2": "simple",
        "HSK3": "moderate",
        "HSK4": "moderate",
        "HSK5": "advanced",
        "HSK6": "advanced"
    }
    
    complexity = level_map.get(hsk_level, "moderate")
    
    # In real implementation, this would call an LLM
    # For now, just return the original text
    return text


def clean_chinese_text(text: str) -> str:
    """
    Clean Chinese text by removing extra whitespace and normalizing punctuation
    
    Args:
        text: Text to clean
    
    Returns:
        Cleaned text
    """
    if not text:
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', '', text)
    
    # Normalize punctuation
    text = text.replace('「', '"').replace('」', '"')
    text = text.replace('『', ''').replace('』', ''')
    
    return text.strip()


def count_chinese_characters(text: str) -> int:
    """
    Count Chinese characters in text
    
    Args:
        text: Text to count
    
    Returns:
        Number of Chinese characters
    """
    return len([char for char in text if '\u4e00' <= char <= '\u9fff'])


def is_classical_chinese(text: str) -> bool:
    """
    Detect if text is classical Chinese (文言文) vs modern Chinese
    (Simplified heuristic)
    
    Args:
        text: Chinese text
    
    Returns:
        True if likely classical Chinese
    """
    # Classical Chinese markers
    classical_markers = ['曰', '乃', '焉', '矣', '哉', '也', '者', '之', '其', '於']
    
    # Count occurrences
    marker_count = sum(1 for marker in classical_markers if marker in text)
    
    # If multiple classical markers present, likely classical Chinese
    return marker_count >= 2


def extract_key_phrases(text: str, max_phrases: int = 5) -> List[str]:
    """
    Extract key phrases from text for RAG query
    
    Args:
        text: Chinese text
        max_phrases: Maximum number of phrases to extract
    
    Returns:
        List of key phrases
    """
    # Simple extraction by splitting on punctuation
    # In production, use proper keyword extraction (TF-IDF, TextRank, etc.)
    
    phrases = re.split(r'[，。！？；]', text)
    phrases = [p.strip() for p in phrases if len(p.strip()) >= 4]
    
    # Sort by length (longer phrases often more meaningful)
    phrases.sort(key=len, reverse=True)
    
    return phrases[:max_phrases]
