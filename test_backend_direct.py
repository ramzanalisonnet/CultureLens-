"""
Direct test of backend by importing main.py
"""
import sys
import os

# Set up environment
os.chdir(r"E:\Programming\CultureLens\backend")
sys.path.insert(0, r"E:\Programming\CultureLens\backend")

# Load environment
from dotenv import load_dotenv
from pathlib import Path
project_root = Path(r"E:\Programming\CultureLens")
env_path = project_root / ".env"
load_dotenv(dotenv_path=env_path)

print(f"API Key from env: {os.getenv('DEEPSEEK_API_KEY')}")
print(f"Mode: {os.getenv('MODE')}")

# Now import and test
from agents.cultural_decoder import create_cultural_decoder
from schemas.api_models import HSKLevel, TextAnalysisRequest

# Create agent with no client (mock mode)
print("\nCreating cultural_decoder...")
cultural_decoder = create_cultural_decoder(llm_client=None)

print("Testing decode...")
try:
    result = cultural_decoder.decode(
        text="指鹿为马",
        context="成语故事",
        hsk_level=HSKLevel.HSK3
    )
    
    print("✅ SUCCESS!")
    print(f"   Literal: {result.literal [:50]}...")
    print(f"   Cultural: {result.cultural_meaning[:50]}...")
    
except Exception as e:
    print(f"❌ ERROR: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
