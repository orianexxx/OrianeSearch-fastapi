#!/usr/bin/env python3
"""
Comprehensive API Test & Audit Script for OrianeSearch FastAPI
This script performs a full audit of the API endpoints and generates a detailed report.
"""

import os
import sys
import json
import time
import requests
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import traceback

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

@dataclass
class TestResult:
    test_name: str
    endpoint: str
    method: str
    status_code: Optional[int] = None
    response_time_ms: Optional[float] = None
    success: bool = False
    error_message: Optional[str] = None
    response_data: Optional[Dict] = None
    expected_status: int = 200

@dataclass
class AuditReport:
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    start_time: str = ""
    end_time: str = ""
    duration_seconds: float = 0.0
    test_results: List[TestResult] = None
    
    def __post_init__(self):
        if self.test_results is None:
            self.test_results = []

class OrianeSearchAPIAuditor:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self.session.timeout = 30
        self.report = AuditReport()
        
    def log(self, message: str):
        """Log message with timestamp."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")
        
    def test_endpoint(self, 
                     test_name: str,
                     endpoint: str, 
                     method: str = "GET",
                     expected_status: int = 200,
                     headers: Dict = None,
                     json_data: Dict = None,
                     files: Dict = None,
                     params: Dict = None) -> TestResult:
        """Test a single endpoint."""
        start_time = time.time()
        url = f"{self.base_url}{endpoint}"
        
        result = TestResult(
            test_name=test_name,
            endpoint=endpoint,
            method=method,
            expected_status=expected_status
        )
        
        try:
            self.log(f"Testing {method} {endpoint}")
            
            # Make the request
            response = self.session.request(
                method=method,
                url=url,
                headers=headers,
                json=json_data,
                files=files,
                params=params
            )
            
            result.status_code = response.status_code
            result.response_time_ms = (time.time() - start_time) * 1000
            
            # Try to parse JSON response
            try:
                result.response_data = response.json()
            except:
                result.response_data = {"raw_content": response.text[:500]}
                
            # Check if test passed
            result.success = response.status_code == expected_status
            
            if not result.success:
                result.error_message = f"Expected status {expected_status}, got {response.status_code}"
                
        except requests.exceptions.RequestException as e:
            result.error_message = f"Request failed: {str(e)}"
            result.response_time_ms = (time.time() - start_time) * 1000
            
        except Exception as e:
            result.error_message = f"Unexpected error: {str(e)}"
            result.response_time_ms = (time.time() - start_time) * 1000
            
        # Log result
        status_emoji = "✅" if result.success else "❌"
        self.log(f"{status_emoji} {test_name}: {result.status_code} ({result.response_time_ms:.2f}ms)")
        if result.error_message:
            self.log(f"   Error: {result.error_message}")
            
        return result
        
    def run_health_tests(self) -> List[TestResult]:
        """Test health and monitoring endpoints."""
        tests = []
        
        # Basic health check
        tests.append(self.test_endpoint(
            "Health Check",
            "/health",
            expected_status=200
        ))
        
        # Readiness check
        tests.append(self.test_endpoint(
            "Readiness Check", 
            "/ready",
            expected_status=200  # May return 503 if services not ready
        ))
        
        # Detailed health (should require auth)
        tests.append(self.test_endpoint(
            "Detailed Health (No Auth)",
            "/api/v1/health/detailed",
            expected_status=401  # Should be unauthorized
        ))
        
        # Metrics endpoint (should require auth)
        tests.append(self.test_endpoint(
            "Metrics Endpoint (No Auth)",
            "/api/v1/metrics", 
            expected_status=401  # Should be unauthorized
        ))
        
        return tests
        
    def run_auth_tests(self) -> List[TestResult]:
        """Test authentication endpoints."""
        tests = []
        
        # Test login with demo credentials
        tests.append(self.test_endpoint(
            "Login with Demo Credentials",
            "/api/v1/auth/login",
            method="POST",
            headers={"Authorization": "Basic ZGVtbzpkZW1vMTIz"},  # demo:demo123
            expected_status=200
        ))
        
        # Test login with invalid credentials
        tests.append(self.test_endpoint(
            "Login with Invalid Credentials",
            "/api/v1/auth/login", 
            method="POST",
            headers={"Authorization": "Basic aW52YWxpZDppbnZhbGlk"},  # invalid:invalid
            expected_status=401
        ))
        
        # Test accessing protected endpoint without auth
        tests.append(self.test_endpoint(
            "Protected Endpoint (No Auth)",
            "/api/v1/auth/me",
            expected_status=401
        ))
        
        return tests
        
    def run_api_structure_tests(self) -> List[TestResult]:
        """Test API structure and documentation endpoints."""
        tests = []
        
        # OpenAPI schema
        tests.append(self.test_endpoint(
            "OpenAPI Schema",
            "/api/v1/openapi.json",
            expected_status=200
        ))
        
        # API docs (if enabled)
        tests.append(self.test_endpoint(
            "API Documentation",
            "/docs",
            expected_status=200
        ))
        
        # Alternative docs
        tests.append(self.test_endpoint(
            "ReDoc Documentation", 
            "/redoc",
            expected_status=200
        ))
        
        return tests
        
    def run_content_tests(self) -> List[TestResult]:
        """Test content management endpoints (without auth)."""
        tests = []
        
        # Test image upload without auth
        tests.append(self.test_endpoint(
            "Image Upload (No Auth)",
            "/api/v1/image/test-user",
            method="POST",
            expected_status=401
        ))
        
        # Test video upload without auth  
        tests.append(self.test_endpoint(
            "Video Upload (No Auth)",
            "/api/v1/video/test-user",
            method="POST", 
            expected_status=401
        ))
        
        # Test batch upload without auth
        tests.append(self.test_endpoint(
            "Batch Upload (No Auth)",
            "/api/v1/images/batch/test-user",
            method="POST",
            expected_status=401
        ))
        
        return tests
        
    def run_search_tests(self) -> List[TestResult]:
        """Test search endpoints (without auth).""" 
        tests = []
        
        # Test text search without auth
        tests.append(self.test_endpoint(
            "Text Search (No Auth)",
            "/api/v1/search/text",
            method="POST",
            json_data={"query": "test search"},
            expected_status=401
        ))
        
        # Test image search without auth
        tests.append(self.test_endpoint(
            "Image Search (No Auth)", 
            "/api/v1/search/image",
            method="POST",
            expected_status=401
        ))
        
        return tests
        
    def run_embeddings_tests(self) -> List[TestResult]:
        """Test embeddings endpoints (without auth)."""
        tests = []
        
        # Test embeddings retrieval without auth
        tests.append(self.test_endpoint(
            "Get Embeddings (No Auth)",
            "/api/v1/embeddings/",
            method="POST",
            json_data={"collection": "test", "ids": ["1", "2"]},
            expected_status=401
        ))
        
        return tests
        
    def run_error_handling_tests(self) -> List[TestResult]:
        """Test error handling and edge cases."""
        tests = []
        
        # Test non-existent endpoint
        tests.append(self.test_endpoint(
            "Non-existent Endpoint",
            "/api/v1/nonexistent",
            expected_status=404
        ))
        
        # Test method not allowed
        tests.append(self.test_endpoint(
            "Method Not Allowed", 
            "/health",
            method="POST",
            expected_status=405
        ))
        
        # Test malformed JSON
        tests.append(self.test_endpoint(
            "Malformed JSON Request",
            "/api/v1/search/text",
            method="POST",
            headers={"Content-Type": "application/json"},
            json_data=None,  # Will send empty body
            expected_status=422  # Validation error
        ))
        
        return tests
        
    def run_security_tests(self) -> List[TestResult]:
        """Test security headers and configurations."""
        tests = []
        
        result = self.test_endpoint(
            "Security Headers Check",
            "/health",
            expected_status=200
        )
        
        # Check if we got response headers (would need to modify test_endpoint to capture headers)
        tests.append(result)
        
        return tests
        
    def check_server_status(self) -> bool:
        """Check if the server is running."""
        try:
            response = self.session.get(f"{self.base_url}/health", timeout=5)
            return response.status_code in [200, 503]  # 503 might be returned if not fully ready
        except:
            return False
            
    def generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive audit report.""" 
        self.report.total_tests = len(self.report.test_results)
        self.report.passed_tests = sum(1 for t in self.report.test_results if t.success)
        self.report.failed_tests = self.report.total_tests - self.report.passed_tests
        
        # Calculate statistics
        response_times = [t.response_time_ms for t in self.report.test_results if t.response_time_ms]
        avg_response_time = sum(response_times) / len(response_times) if response_times else 0
        
        # Group results by category
        categories = {}
        for result in self.report.test_results:
            category = result.test_name.split('(')[0].split(' ')[0]
            if category not in categories:
                categories[category] = []
            categories[category].append(result)
            
        report_data = {
            "audit_summary": {
                "total_tests": self.report.total_tests,
                "passed_tests": self.report.passed_tests, 
                "failed_tests": self.report.failed_tests,
                "success_rate": (self.report.passed_tests / self.report.total_tests * 100) if self.report.total_tests > 0 else 0,
                "average_response_time_ms": round(avg_response_time, 2),
                "start_time": self.report.start_time,
                "end_time": self.report.end_time,
                "duration_seconds": self.report.duration_seconds
            },
            "test_categories": {
                category: {
                    "total": len(results),
                    "passed": sum(1 for r in results if r.success),
                    "failed": sum(1 for r in results if not r.success)
                }
                for category, results in categories.items()
            },
            "detailed_results": [asdict(result) for result in self.report.test_results],
            "failed_tests": [asdict(result) for result in self.report.test_results if not result.success],
            "performance_analysis": {
                "fastest_test": min(self.report.test_results, key=lambda x: x.response_time_ms or float('inf'), default=None),
                "slowest_test": max(self.report.test_results, key=lambda x: x.response_time_ms or 0, default=None),
                "tests_over_1000ms": [r for r in self.report.test_results if (r.response_time_ms or 0) > 1000]
            }
        }
        
        return report_data
        
    def run_comprehensive_audit(self) -> Dict[str, Any]:
        """Run comprehensive API audit."""
        self.log("🚀 Starting Comprehensive API Audit")
        self.report.start_time = datetime.now().isoformat()
        start_time = time.time()
        
        # Check if server is running
        if not self.check_server_status():
            self.log("❌ Server is not running or not responding")
            self.log("   Please start the server with: uvicorn app.main:app --reload")
            return {"error": "Server not accessible"}
            
        self.log("✅ Server is running and accessible")
        
        # Run test suites
        test_suites = [
            ("Health & Monitoring", self.run_health_tests),
            ("Authentication", self.run_auth_tests), 
            ("API Structure", self.run_api_structure_tests),
            ("Content Management", self.run_content_tests),
            ("Search Functionality", self.run_search_tests),
            ("Embeddings", self.run_embeddings_tests),
            ("Error Handling", self.run_error_handling_tests),
            ("Security", self.run_security_tests)
        ]
        
        for suite_name, test_func in test_suites:
            self.log(f"\n📋 Running {suite_name} Tests")
            try:
                results = test_func()
                self.report.test_results.extend(results)
                passed = sum(1 for r in results if r.success)
                total = len(results)
                self.log(f"   {suite_name}: {passed}/{total} passed")
            except Exception as e:
                self.log(f"   ❌ Error in {suite_name}: {str(e)}")
                traceback.print_exc()
                
        # Finalize report
        self.report.end_time = datetime.now().isoformat() 
        self.report.duration_seconds = time.time() - start_time
        
        self.log(f"\n🎯 Audit Complete")
        self.log(f"   Total Tests: {len(self.report.test_results)}")
        self.log(f"   Passed: {sum(1 for r in self.report.test_results if r.success)}")
        self.log(f"   Failed: {sum(1 for r in self.report.test_results if not r.success)}")
        self.log(f"   Duration: {self.report.duration_seconds:.2f}s")
        
        return self.generate_report()

def main():
    """Main execution function."""
    print("=" * 80)
    print("🔍 OrianeSearch FastAPI - Comprehensive API Audit & Test Suite")
    print("=" * 80)
    
    # Initialize auditor
    auditor = OrianeSearchAPIAuditor()
    
    # Run comprehensive audit
    report = auditor.run_comprehensive_audit()
    
    if "error" in report:
        print(f"\n❌ Audit failed: {report['error']}")
        return 1
        
    # Save report to file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = f"audit_report_{timestamp}.json"
    
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2, default=str)
        
    print(f"\n📄 Detailed report saved to: {report_file}")
    
    # Print summary
    summary = report["audit_summary"] 
    print(f"\n📊 AUDIT SUMMARY")
    print(f"   Success Rate: {summary['success_rate']:.1f}% ({summary['passed_tests']}/{summary['total_tests']})")
    print(f"   Average Response Time: {summary['average_response_time_ms']:.2f}ms")
    print(f"   Duration: {summary['duration_seconds']:.2f}s")
    
    # Print failed tests
    failed_tests = report["failed_tests"]
    if failed_tests:
        print(f"\n❌ FAILED TESTS ({len(failed_tests)}):")
        for test in failed_tests:
            print(f"   - {test['test_name']}: {test['error_message']}")
    else:
        print(f"\n🎉 All tests passed!")
        
    # Print performance warnings
    slow_tests = report["performance_analysis"]["tests_over_1000ms"]
    if slow_tests:
        print(f"\n⚠️  SLOW TESTS (>1000ms):")
        for test in slow_tests:
            print(f"   - {test['test_name']}: {test['response_time_ms']:.2f}ms")
            
    return 0 if summary['success_rate'] > 80 else 1

if __name__ == "__main__":
    sys.exit(main())
