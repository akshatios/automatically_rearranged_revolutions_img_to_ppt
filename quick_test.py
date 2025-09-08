"""
Quick test script for the PowerPoint Generator API on port 8001.
Run this while the server is running to test basic functionality.
"""

import requests
import json

BASE_URL = "http://localhost:8001"

def test_api():
    print("🔍 Testing PowerPoint Generator API on port 8001...")
    print("="*50)
    
    # Test health endpoint
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Server is healthy!")
            print(f"   Status: {data['status']}")
            print(f"   Service: {data['service']}")
            print(f"   Timestamp: {data['timestamp']}")
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Cannot connect to server: {e}")
        print("💡 Make sure the server is running: python start_server.py")
        return False
    
    # Test templates endpoint
    try:
        response = requests.get(f"{BASE_URL}/templates", timeout=5)
        if response.status_code == 200:
            templates = response.json()
            print(f"\n📋 Available Templates ({len(templates)}):")
            for template_id, info in templates.items():
                print(f"   • {info['name']}: {info['description']}")
        else:
            print(f"❌ Templates request failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Error getting templates: {e}")
    
    # Test root endpoint
    try:
        response = requests.get(f"{BASE_URL}/", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"\n🚀 API Info:")
            print(f"   Message: {data['message']}")
            print(f"   Version: {data['version']}")
            print(f"   Endpoints: {len(data['endpoints'])} available")
        else:
            print(f"❌ Root request failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Error getting API info: {e}")
    
    print(f"\n🌐 Access Points:")
    print(f"   📍 API: {BASE_URL}")
    print(f"   📚 Docs: {BASE_URL}/docs")
    print(f"   🔄 ReDoc: {BASE_URL}/redoc")
    print(f"   ❤️  Health: {BASE_URL}/health")
    
    print(f"\n✅ API is ready for use!")
    return True

if __name__ == "__main__":
    test_api()
