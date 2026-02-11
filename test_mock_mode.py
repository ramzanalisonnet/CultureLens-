"""
Test mock mode directly
"""
import sys
sys.path.insert(0, r"E:\Programming\CultureLens\backend")

from agents.cultural_decoder import create_cultural_decoder
from schemas.api_models import HSKLevel

# Create decoder without LLM client (mock mode)
decoder = create_cultural_decoder(llm_client=None)

# Test
try:
    result = decoder.decode(
        text="指鹿为马",
        context="成语故事",
        hsk_level=HSKLevel.HSK3
    )
    
    print("SUCCESS!")
    print(f"Literal: {result.literal}")
    print(f"Cultural meaning: {result.cultural_meaning}")
    print(f"Western analogy: {result.western_analogy}")
    print(f"Type: {type(result)}")
    
except Exception as e:
    print(f"ERROR: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
