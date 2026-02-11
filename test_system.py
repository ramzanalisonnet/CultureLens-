"""
CultureLens System Test
Quick verification that all components are working
"""

import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_dir))

def test_imports():
    """Test that all modules can be imported"""
    print("🔍 Testing imports...")
    
    try:
        from schemas import api_models
        print("  ✅ Schemas imported")
        
        from agents import cultural_decoder, subtext_analyzer, relationship_graph
        print("  ✅ Agents imported")
        
        from rag import vector_store, document_loader
        print("  ✅ RAG system imported")
        
        from utils import text_processing
        print("  ✅ Utils imported")
        
        return True
    except Exception as e:
        print(f"  ❌ Import error: {e}")
        return False


def test_rag_system():
    """Test RAG system initialization"""
    print("\n🔍 Testing RAG system...")
    
    try:
        from rag.document_loader import load_literature_corpus
        documents = load_literature_corpus()
        print(f"  ✅ Loaded {len(documents)} documents")
        
        from rag.vector_store import VectorStore
        vs = VectorStore()
        if vs.count_documents() == 0:
            vs.add_documents(documents)
        print(f"  ✅ Vector store has {vs.count_documents()} documents")
        
        return True
    except Exception as e:
        print(f"  ❌ RAG error: {e}")
        return False


def test_agents():
    """Test agent initialization"""
    print("\n🔍 Testing agents...")
    
    try:
        from agents import create_cultural_decoder, create_subtext_analyzer, create_relationship_graph_agent
        
        decoder = create_cultural_decoder()
        print("  ✅ Cultural Decoder created")
        
        analyzer = create_subtext_analyzer()
        print("  ✅ Subtext Analyzer created")
        
        graph_agent = create_relationship_graph_agent()
        print("  ✅ Relationship Graph Agent created")
        
        return True
    except Exception as e:
        print(f"  ❌ Agent error: {e}")
        return False


def test_mock_analysis():
    """Test analysis in mock mode"""
    print("\n🔍 Testing mock analysis...")
    
    try:
        from agents import create_cultural_decoder
        from schemas.api_models import HSKLevel
        
        decoder = create_cultural_decoder(llm_client=None)  # Mock mode
        result = decoder.decode("指鹿为马", "赵高欲为乱", HSKLevel.HSK4)
        
        print(f"  ✅ Cultural analysis returned")
        print(f"     Literal: {result.literal[:50]}...")
        
        return True
    except Exception as e:
        print(f"  ❌ Analysis error: {e}")
        return False


def test_text_processing():
    """Test text processing utilities"""
    print("\n🔍 Testing text processing...")
    
    try:
        from utils.text_processing import (
            extract_characters,
            detect_idioms,
            is_classical_chinese,
            count_chinese_characters
        )
        
        text = "刘备、关羽、张飞桃园结义"
        
        chars = extract_characters(text)
        print(f"  ✅ Extracted {len(chars)} characters: {chars}")
        
        char_count = count_chinese_characters(text)
        print(f"  ✅ Counted {char_count} Chinese characters")
        
        is_classical = is_classical_chinese("乃先设验，持鹿献于二世")
        print(f"  ✅ Classical Chinese detection: {is_classical}")
        
        return True
    except Exception as e:
        print(f"  ❌ Text processing error: {e}")
        return False


def main():
    """Run all tests"""
    print("=" * 60)
    print("🏮 CultureLens System Test")
    print("=" * 60)
    
    tests = [
        ("Imports", test_imports),
        ("RAG System", test_rag_system),
        ("Agents", test_agents),
        ("Mock Analysis", test_mock_analysis),
        ("Text Processing", test_text_processing)
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n❌ Test '{name}' failed with exception: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Test Summary")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {name}")
    
    print("=" * 60)
    print(f"Result: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! CultureLens is ready to use.")
        print("\nNext steps:")
        print("  1. Run backend: cd backend && python run_backend.py")
        print("  2. Run frontend: cd frontend && python run_frontend.py")
        print("  3. Or run both: python run_app.py")
    else:
        print("⚠️  Some tests failed. Please check the errors above.")
        print("   Make sure all dependencies are installed: pip install -r requirements.txt")
    
    print("=" * 60)
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
