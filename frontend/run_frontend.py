#!/usr/bin/env python
"""
CultureLens Frontend Runner
Starts the Streamlit frontend application
"""

import sys
from pathlib import Path

# Load environment variables from project root
try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None
frontend_dir = Path(__file__).parent
project_root = frontend_dir.parent
env_path = project_root / ".env"
if load_dotenv:
    load_dotenv(dotenv_path=env_path)

if __name__ == "__main__":
    import subprocess
    
    frontend_dir = Path(__file__).parent
    app_file = frontend_dir / "streamlit_app.py"
    
    print("=" * 60)
    print("🏮 CultureLens Frontend")
    print("=" * 60)
    print("Starting Streamlit UI...")
    print("The app will open in your browser automatically")
    print("=" * 60)
    print("⚠️  Make sure the backend server is running on http://localhost:8001")
    print("=" * 60)
    
    # Run Streamlit
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        str(app_file),
        "--server.port", "8501",
        "--server.address", "localhost"
    ])
