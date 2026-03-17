#!/usr/bin/env python
"""
CultureLens Backend Server Runner
Starts the FastAPI backend server
"""

import os
import sys
from pathlib import Path

# Add backend to Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

# Load environment variables from project root
try:
    from dotenv import load_dotenv
    project_root = backend_dir.parent
    env_path = project_root / ".env"
    load_dotenv(dotenv_path=env_path)
except ImportError:
    pass

if __name__ == "__main__":
    import uvicorn
    
    # Configuration
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8001))
    
    print("=" * 60)
    print("🏮 CultureLens Backend Server")
    print("=" * 60)
    print(f"Starting server on {host}:{port}")
    print(f"API docs: http://localhost:{port}/docs")
    print(f"Health check: http://localhost:{port}/health")
    print("=" * 60)
    
    # Check for API key
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        print("⚠️  Warning: No API key found!")
        print("   Running in MOCK MODE - responses will be simulated")
        print("   To use real LLM, set OPENAI_API_KEY or DEEPSEEK_API_KEY in .env")
        print("=" * 60)
    
    # Run server
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=False,  # Temporarily disabled for testing
        log_level="info"
    )
