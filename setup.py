#!/usr/bin/env python
"""
CultureLens Setup and Installation Script
Automates the setup process for CultureLens
"""

import subprocess
import sys
from pathlib import Path

def print_header(text):
    """Print formatted header"""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60)

def check_python_version():
    """Check if Python version is >= 3.10"""
    print_header("Checking Python Version")
    version = sys.version_info
    print(f"Python version: {version.major}.{version.minor}.{version.micro}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print("❌ Error: Python 3.10 or higher is required")
        print("   Please upgrade Python and try again")
        return False
    
    print("✅ Python version is compatible")
    return True

def install_dependencies():
    """Install required packages"""
    print_header("Installing Dependencies")
    
    project_root = Path(__file__).resolve().parent
    req_file = project_root / "requirements.txt"
    
    try:
        print("Installing packages from requirements.txt...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", str(req_file)
        ])
        print("✅ All dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing dependencies: {e}")
        return False

def setup_environment():
    """Set up environment file"""
    print_header("Setting Up Environment")
    
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if env_file.exists():
        print("⚠️  .env file already exists")
        response = input("   Do you want to overwrite it? (y/N): ")
        if response.lower() != 'y':
            print("   Keeping existing .env file")
            return True
    
    if env_example.exists():
        try:
            # Copy .env.example to .env
            with open(env_example, 'r') as src:
                content = src.read()
            
            with open(env_file, 'w') as dst:
                dst.write(content)
            
            print("✅ Created .env file from .env.example")
            print("\n📝 Next steps:")
            print("   1. Edit .env file to add your API keys")
            print("   2. Or leave it as-is to run in mock mode (no API key needed)")
            return True
        except Exception as e:
            print(f"❌ Error creating .env file: {e}")
            return False
    else:
        print("⚠️  .env.example not found")
        print("   You can create .env manually if needed")
        return True

def verify_structure():
    """Verify project structure"""
    print_header("Verifying Project Structure")
    
    project_root = Path(__file__).resolve().parent
    
    required_dirs = [
        "backend",
        "backend/agents",
        "backend/annotations",
        "backend/rag",
        "backend/schemas",
        "backend/utils",
        "backend/prompts",
        "frontend",
        "data",
        "data/literature_corpus"
    ]
    
    required_files = [
        "backend/main.py",
        "backend/agents/cultural_decoder.py",
        "backend/agents/subtext_analyzer.py",
        "backend/agents/relationship_graph.py",
        "backend/agents/timeline_generator.py",
        "backend/agents/poetry_analyzer.py",
        "backend/annotations/annotation_manager.py",
        "backend/rag/vector_store.py",
        "backend/rag/document_loader.py",
        "frontend/streamlit_app.py",
        "frontend/annotation_page.py",
        "requirements.txt",
        "README.md"
    ]
    
    all_good = True
    
    # Check directories
    for dir_path in required_dirs:
        if not (project_root / dir_path).exists():
            print(f"❌ Missing directory: {dir_path}")
            all_good = False
    
    # Check files
    for file_path in required_files:
        if not (project_root / file_path).exists():
            print(f"❌ Missing file: {file_path}")
            all_good = False
    
    if all_good:
        print("✅ All required files and directories present")
    else:
        print("\n⚠️  Some files/directories are missing")
        print("   The application may not work correctly")
    
    return all_good

def run_tests():
    """Run system tests"""
    print_header("Running System Tests")
    
    try:
        result = subprocess.run([sys.executable, "test_system.py"], 
                              capture_output=False, 
                              text=True)
        return result.returncode == 0
    except Exception as e:
        print(f"❌ Error running tests: {e}")
        return False

def main():
    """Main setup function"""
    print_header("🏮 CultureLens Setup Script")
    print("This script will set up CultureLens on your system")
    
    # Step 1: Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Step 2: Verify structure
    if not verify_structure():
        print("\n⚠️  Continuing anyway...")
    
    # Step 3: Install dependencies
    print("\n📦 Ready to install dependencies")
    response = input("   Proceed with installation? (Y/n): ")
    if response.lower() not in ['', 'y', 'yes']:
        print("   Skipping installation")
    else:
        if not install_dependencies():
            print("\n❌ Setup failed during dependency installation")
            sys.exit(1)
    
    # Step 4: Set up environment
    setup_environment()
    
    # Step 5: Run tests (optional)
    print_header("Testing")
    response = input("Would you like to run system tests? (Y/n): ")
    if response.lower() in ['', 'y', 'yes']:
        run_tests()
    
    # Success!
    print_header("✅ Setup Complete!")
    print("\n🎉 CultureLens is ready to use!")
    print("\n📚 Next steps:")
    print("   1. (Optional) Edit .env file to add API keys")
    print("   2. Start the application:")
    print("      • All-in-one: python run_app.py")
    print("      • Backend only: cd backend && python run_backend.py")
    print("      • Frontend only: cd frontend && python run_frontend.py")
    print("\n   3. Open http://localhost:8501 in your browser")
    print("\n💡 Tip: Run without API keys to test in mock mode first!")
    print("=" * 60)

if __name__ == "__main__":
    main()
