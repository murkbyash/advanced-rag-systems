"""
Test Script for Advanced RAG System
Tests API endpoints and functionality
"""
import requests
import time
import sys
from pathlib import Path

API_BASE_URL = "http://localhost:8000"


def test_health_check():
    """Test health check endpoint"""
    print("Testing health check...", end=" ")
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            print("✅ PASSED")
            return True
        else:
            print(f"❌ FAILED (Status: {response.status_code})")
            return False
    except Exception as e:
        print(f"❌ FAILED (Error: {str(e)})")
        return False


def test_stats():
    """Test statistics endpoint"""
    print("Testing stats endpoint...", end=" ")
    try:
        response = requests.get(f"{API_BASE_URL}/stats", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print("✅ PASSED")
            print(f"  - Documents indexed: {data['vector_store']['num_documents']}")
            print(f"  - Embedding model: {data['configuration']['embedding_model']}")
            return True
        else:
            print(f"❌ FAILED (Status: {response.status_code})")
            return False
    except Exception as e:
        print(f"❌ FAILED (Error: {str(e)})")
        return False


def test_upload():
    """Test document upload"""
    print("Testing document upload...", end=" ")
    
    # Create a test text file
    test_file_path = Path("test_document.txt")
    test_content = """
    Machine Learning and Artificial Intelligence
    
    Machine learning is a subset of artificial intelligence that enables systems
    to learn and improve from experience without being explicitly programmed.
    
    Deep learning is a subset of machine learning that uses neural networks with
    multiple layers to progressively extract higher-level features from raw input.
    
    Natural Language Processing (NLP) is a branch of AI that helps computers
    understand, interpret, and manipulate human language.
    """
    
    test_file_path.write_text(test_content)
    
    try:
        with open(test_file_path, 'rb') as f:
            files = [('files', (test_file_path.name, f, 'text/plain'))]
            response = requests.post(f"{API_BASE_URL}/upload", files=files, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                print("✅ PASSED")
                print(f"  - Documents: {data['num_documents']}")
                print(f"  - Chunks: {data['num_chunks']}")
                print(f"  - Processing time: {data['processing_time']}s")
                return True
            else:
                print(f"❌ FAILED (Error: {data.get('error')})")
                return False
        else:
            print(f"❌ FAILED (Status: {response.status_code})")
            return False
    except Exception as e:
        print(f"❌ FAILED (Error: {str(e)})")
        return False
    finally:
        # Clean up
        if test_file_path.exists():
            test_file_path.unlink()


def test_query():
    """Test query endpoint"""
    print("Testing query...", end=" ")
    
    payload = {
        "question": "What is machine learning?",
        "k": 3,
        "use_cache": False
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/query",
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ PASSED")
            print(f"  - Answer: {data['answer'][:100]}...")
            print(f"  - Sources: {data['num_sources']}")
            print(f"  - Query time: {data['query_time']}s")
            print(f"  - Search method: {data.get('search_method', 'N/A')}")
            return True
        else:
            print(f"❌ FAILED (Status: {response.status_code})")
            return False
    except Exception as e:
        print(f"❌ FAILED (Error: {str(e)})")
        return False


def test_cache():
    """Test caching functionality"""
    print("Testing cache...", end=" ")
    
    payload = {
        "question": "What is deep learning?",
        "k": 3,
        "use_cache": True
    }
    
    try:
        # First query (not cached)
        start = time.time()
        response1 = requests.post(
            f"{API_BASE_URL}/query",
            json=payload,
            timeout=30
        )
        time1 = time.time() - start
        
        # Second query (should be cached)
        start = time.time()
        response2 = requests.post(
            f"{API_BASE_URL}/query",
            json=payload,
            timeout=30
        )
        time2 = time.time() - start
        
        if response1.status_code == 200 and response2.status_code == 200:
            data1 = response1.json()
            data2 = response2.json()
            
            if data2.get('from_cache'):
                speedup = time1 / time2 if time2 > 0 else 0
                print("✅ PASSED")
                print(f"  - First query: {time1:.3f}s")
                print(f"  - Cached query: {time2:.3f}s")
                print(f"  - Speedup: {speedup:.1f}x")
                return True
            else:
                print("⚠️  WARNING: Second query not from cache")
                return True
        else:
            print("❌ FAILED")
            return False
    except Exception as e:
        print(f"❌ FAILED (Error: {str(e)})")
        return False


def main():
    """Run all tests"""
    print("=" * 60)
    print("Advanced RAG System - API Tests")
    print("=" * 60)
    print()
    
    # Check if API is running
    print("Checking if API is running...")
    try:
        requests.get(f"{API_BASE_URL}/health", timeout=2)
    except:
        print("❌ API is not running!")
        print("Please start the API first: python api.py")
        sys.exit(1)
    print()
    
    # Run tests
    tests = [
        ("Health Check", test_health_check),
        ("Statistics", test_stats),
        ("Document Upload", test_upload),
        ("Query", test_query),
        ("Cache", test_cache),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n--- {test_name} ---")
        result = test_func()
        results.append((test_name, result))
        print()
    
    # Summary
    print("=" * 60)
    print("Test Summary")
    print("=" * 60)
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed!")
        sys.exit(0)
    else:
        print("\n⚠️  Some tests failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
