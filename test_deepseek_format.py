"""
Test DeepSeek API response format
"""
import os
from dotenv import load_dotenv
from openai import OpenAI

# Load environment
load_dotenv()

api_key = os.getenv("DEEPSEEK_API_KEY")
api_base = os.getenv("DEEPSEEK_API_BASE")

print(f"Testing with DeepSeek API...")
print(f"API Base: {api_base}")

client = OpenAI(api_key=api_key, base_url=api_base)

# Test with the actual prompt format
prompt = """You are a patient and warm Chinese literature teacher.

Analyze this Chinese text and provide a structured cultural explanation.

Text: 你好
Context: 问候

Provide your analysis in this JSON format:
{
  "literal": "word-by-word literal translation",
  "cultural_meaning": "cultural and symbolic meaning",
  "historical_background": "historical origin and context",
  "western_analogy": "cross-cultural equivalent or analogy",
  "modern_usage": "how it's used in modern Chinese"
}"""

try:
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": "You are a helpful Chinese literature teacher. Always respond with valid JSON."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.3,
        max_tokens=1000
    )
    
    content = response.choices[0].message.content
    print("\n=== RAW RESPONSE ===")
    print(content)
    print(f"\n=== LENGTH: {len(content)} ===")
    
    # Try to parse
    import json
    json_start = content.find("{")
    json_end = content.rfind("}") + 1
    
    if json_start != -1 and json_end > json_start:
        json_str = content[json_start:json_end]
        print(f"\n=== EXTRACTED JSON ===")
        print(json_str)
        
        parsed = json.loads(json_str)
        print(f"\n=== PARSED SUCCESSFULLY ===")
        print(f"Keys: {list(parsed.keys())}")
        for key, value in parsed.items():
            print(f"\n{key}: {value[:100]}..." if len(str(value)) > 100 else f"\n{key}: {value}")
    else:
        print("\n❌ No JSON found in response")
        
except Exception as e:
    print(f"\n❌ Error: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
