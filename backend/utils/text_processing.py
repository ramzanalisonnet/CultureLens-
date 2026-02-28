"""
Text Processing Utilities for CultureLens
"""

import re
from typing import List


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
    # Pattern 1: 2-3 CJK character names before action verbs
    pattern1 = r'([\u4e00-\u9fff]{2,3})[曰说道见听想笑哭走来去]'
    matches1 = re.findall(pattern1, text)
    characters.extend(matches1)
    
    # Pattern 2: Names with common surnames (surname + 1-2 CJK chars)
    common_surnames = ['贾', '林', '薛', '王', '刘', '关', '张', '赵', '孙', '周',
                       '诸葛', '司马', '欧阳']
    for surname in common_surnames:
        pattern = f'{surname}[\u4e00-\u9fff]{{1,2}}'
        matches = re.findall(pattern, text)
        characters.extend(matches)
    
    # Remove duplicates and clean
    characters = list(set(characters))
    characters = [c.strip() for c in characters if len(c) >= 2]
    
    return characters
