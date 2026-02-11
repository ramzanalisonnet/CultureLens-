"""
Test DeepSeek API directly
"""
import os
from dotenv import load_dotenv  
from openai import OpenAI

# Load environment
load_dotenv()

# Initialize client
api_key = os.getenv("DEEPSEEK_API_KEY")
api_base = os.getenv("DEEPSEEK_API_BASE")

print(f"API Key: {api_key[:20]}...")
print(f"API Base: {api_base}")

client = OpenAI(api_key=api_key, base_url=api_base)

# Test request
try:
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": "You are a helpful assistant. Respond in JSON format."},
            {"role": "user", "content": 'Return this JSON: {"test": "value", "number": 123}'}
        ],
        temperature=0.3,
        max_tokens=500
    )
    
    print("\n=== Response ===")
    print(f"Model: {response.model}")
    print(f"Content: {response.choices[0].message.content}")
    print(f"Content type: {type(response.choices[0].message.content)}")
    print(f"Content length: {len(response.choices[0].message.content)}")
    
    # Try to parse
    import json
    content = response.choices[0].message.content
    if content:
        parsed = json.loads(content)
        print(f"\nParsed successfully: {parsed}")
        
except Exception as e:
    print(f"Error: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
