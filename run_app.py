#!/usr/bin/env python
"""
CultureLens Master Runner
Starts both backend and frontend in separate processes
"""

import subprocess
import sys
import time
from pathlib import Path

def main():
    print("=" * 60)
    print("🏮 CultureLens - Starting Full Application")
    print("=" * 60)
    
    project_root = Path(__file__).parent
    backend_script = project_root / "backend" / "run_backend.py"
    frontend_script = project_root / "frontend" / "run_frontend.py"
    
    # Check if scripts exist
    if not backend_script.exists():
        print(f"❌ Backend script not found: {backend_script}")
        return
    
    if not frontend_script.exists():
        print(f"❌ Frontend script not found: {frontend_script}")
        return
    
    print("\n📝 Starting backend server...")
    print("   (This will take a few seconds to initialize)")
    
    # Start backend
    backend_process = subprocess.Popen(
        [sys.executable, str(backend_script)],
        cwd=str(backend_script.parent)
    )
    
    # Wait for backend to start (poll health endpoint)
    import requests as _req
    print("\n⏳ Waiting for backend to initialize...")
    for _i in range(30):
        time.sleep(1)
        try:
            if _req.get("http://localhost:8001/health", timeout=2).status_code == 200:
                print("   ✅ Backend is ready!")
                break
        except Exception:
            pass
    else:
        print("   ⚠️  Backend may still be starting – continuing anyway")
    
    print("\n🎨 Starting frontend UI...")
    print("   (Your browser will open automatically)")
    
    # Start frontend
    frontend_process = subprocess.Popen(
        [sys.executable, str(frontend_script)],
        cwd=str(frontend_script.parent)
    )
    
    print("\n" + "=" * 60)
    print("✅ CultureLens is running!")
    print("=" * 60)
    print("Backend API: http://localhost:8001")
    print("Frontend UI: http://localhost:8501")
    print("API Docs: http://localhost:8001/docs")
    print("=" * 60)
    print("\nPress Ctrl+C to stop both servers")
    print("=" * 60)
    
    try:
        # Wait for processes
        backend_process.wait()
        frontend_process.wait()
    except KeyboardInterrupt:
        print("\n\n🛑 Stopping CultureLens...")
        backend_process.terminate()
        frontend_process.terminate()
        # Wait for processes to exit (with timeout and force-kill fallback)
        for proc in [backend_process, frontend_process]:
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        print("✅ Shutdown complete")

if __name__ == "__main__":
    main()
