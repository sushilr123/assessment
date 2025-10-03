#!/usr/bin/env python3
"""
Coverage Planning System Validation Script

This script validates that all components of the coverage planning system
are working correctly by running a comprehensive set of checks.
"""

import requests
import time
import json
import subprocess
import sys
from pathlib import Path

def colored_print(message, color='reset'):
    """Print colored text to terminal"""
    colors = {
        'red': '\033[91m',
        'green': '\033[92m',
        'yellow': '\033[93m',
        'blue': '\033[94m',
        'reset': '\033[0m'
    }
    print(f"{colors.get(color, '')}{message}{colors['reset']}")

def check_server_running():
    """Check if the server is running"""
    try:
        response = requests.get("http://127.0.0.1:8000/health", timeout=5)
        return response.status_code == 200
    except requests.RequestException:
        return False

def run_tests():
    """Run the test suite"""
    try:
        result = subprocess.run([
            sys.executable, "-m", "pytest", "tests/", "-v", "--tb=short"
        ], capture_output=True, text=True, timeout=120)
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", "Tests timed out after 120 seconds"

def test_api_endpoints():
    """Test core API endpoints"""
    base_url = "http://127.0.0.1:8000"
    
    tests = []
    
    # Test health endpoint
    try:
        response = requests.get(f"{base_url}/health")
        tests.append(("Health Check", response.status_code == 200))
    except Exception as e:
        tests.append(("Health Check", False))
    
    # Test metrics endpoint
    try:
        response = requests.get(f"{base_url}/metrics")
        tests.append(("Metrics Endpoint", response.status_code == 200))
    except Exception as e:
        tests.append(("Metrics Endpoint", False))
    
    # Test plan creation
    plan_data = {
        "name": "Validation Test Plan",
        "wall": {"width": 5.0, "height": 5.0},
        "obstacles": [
            {"x": 2.0, "y": 2.0, "width": 1.0, "height": 1.0, "label": "test"}
        ],
        "planner": "lawnmower",
        "resolution": 0.5,
        "notes": "Automated validation test"
    }
    
    try:
        response = requests.post(f"{base_url}/api/v1/plan", json=plan_data)
        plan_created = response.status_code == 200
        tests.append(("Plan Creation", plan_created))
        
        if plan_created:
            plan_id = response.json()["trajectory_id"]
            
            # Test plan retrieval
            response = requests.get(f"{base_url}/api/v1/plan/{plan_id}")
            tests.append(("Plan Retrieval", response.status_code == 200))
            
            # Test plan listing
            response = requests.get(f"{base_url}/api/v1/plan")
            tests.append(("Plan Listing", response.status_code == 200))
            
            # Test plan deletion
            response = requests.delete(f"{base_url}/api/v1/plan/{plan_id}")
            tests.append(("Plan Deletion", response.status_code == 200))
        
    except Exception as e:
        tests.append(("Plan Creation", False))
        tests.append(("Plan Retrieval", False))
        tests.append(("Plan Listing", False))
        tests.append(("Plan Deletion", False))
    
    # Test stats endpoint
    try:
        response = requests.get(f"{base_url}/api/v1/stats")
        tests.append(("Statistics Endpoint", response.status_code == 200))
    except Exception as e:
        tests.append(("Statistics Endpoint", False))
    
    return tests

def check_file_structure():
    """Check that all required files exist"""
    required_files = [
        "README.md",
        "requirements.txt",
        "backend/run_server.py",
        "backend/app/main.py",
        "backend/app/routes.py",
        "backend/app/models.py",
        "backend/app/database.py",
        "backend/app/db_helpers.py",
        "backend/app/planner.py",
        "frontend/index.html",
        "frontend/app.js",
        "tests/conftest.py",
        "tests/test_api.py",
        "tests/test_database.py",
        "tests/test_planner.py",
        "Dockerfile",
        "docker-compose.yml",
        "API_DOCUMENTATION.md"
    ]
    
    missing_files = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    return len(missing_files) == 0, missing_files

def main():
    """Main validation function"""
    colored_print("🔍 Coverage Planning System Validation", 'blue')
    colored_print("=" * 50, 'blue')
    
    # Check file structure
    colored_print("\n📁 Checking File Structure...", 'yellow')
    files_ok, missing_files = check_file_structure()
    if files_ok:
        colored_print("✅ All required files present", 'green')
    else:
        colored_print("❌ Missing files:", 'red')
        for file in missing_files:
            colored_print(f"   - {file}", 'red')
        return False
    
    # Run unit tests
    colored_print("\n🧪 Running Unit Tests...", 'yellow')
    tests_passed, stdout, stderr = run_tests()
    if tests_passed:
        colored_print("✅ All tests passed", 'green')
    else:
        colored_print("❌ Tests failed", 'red')
        print(stderr)
        return False
    
    # Check if server is running
    colored_print("\n🌐 Checking Server Status...", 'yellow')
    server_running = check_server_running()
    if server_running:
        colored_print("✅ Server is running at http://127.0.0.1:8000", 'green')
        
        # Test API endpoints
        colored_print("\n🔗 Testing API Endpoints...", 'yellow')
        api_tests = test_api_endpoints()
        
        all_passed = True
        for test_name, passed in api_tests:
            if passed:
                colored_print(f"✅ {test_name}", 'green')
            else:
                colored_print(f"❌ {test_name}", 'red')
                all_passed = False
        
        if all_passed:
            colored_print("\n🎉 All API tests passed!", 'green')
        else:
            colored_print("\n❌ Some API tests failed", 'red')
            return False
    else:
        colored_print("⚠️  Server is not running", 'yellow')
        colored_print("   Start the server with: python backend/run_server.py", 'yellow')
    
    # Final summary
    colored_print("\n🎯 Validation Summary", 'blue')
    colored_print("=" * 20, 'blue')
    colored_print("✅ File structure complete", 'green')
    colored_print("✅ Unit tests passing", 'green')
    if server_running:
        colored_print("✅ Server operational", 'green')
        colored_print("✅ API endpoints functional", 'green')
    
    colored_print("\n🚀 Coverage Planning System is ready for deployment!", 'green')
    
    if server_running:
        colored_print("\n📱 Access Points:", 'blue')
        colored_print("   Web Interface: http://127.0.0.1:8000", 'blue')
        colored_print("   API Docs: http://127.0.0.1:8000/docs", 'blue')
        colored_print("   Health Check: http://127.0.0.1:8000/health", 'blue')
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)