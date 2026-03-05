"""
Project Prism — Load Tests

Performance and load testing for API endpoints.
Uses locust for load testing.

To run:
    pip install locust
    locust -f tests/test_load.py --host=http://localhost:8000
"""

import pytest

# Try to import locust - skip tests if not available
try:
    from locust import HttpUser, task, between
    LOCUST_AVAILABLE = True
except ImportError:
    LOCUST_AVAILABLE = False
    # Create dummy classes to prevent import errors
    class HttpUser:
        pass
    def task(weight=1):
        def decorator(func):
            return func
        return decorator
    def between(min_val, max_val):
        return 1


# Skip locust-based tests if locust not installed
pytestmark = pytest.mark.skipif(
    not LOCUST_AVAILABLE,
    reason="Locust not installed. Run: pip install locust"
)

import random


class PrismAPIUser(HttpUser):
    """
    Simulates a typical user interacting with Project Prism API.
    """
    
    # Wait 1-3 seconds between tasks
    wait_time = between(1, 3)
    
    def on_start(self):
        """Run on user start - seed demo data."""
        self.client.post("/api/demo/seed")
        self.categories = [
            "mm_hair", "mm_beard", "mm_nutrition", "mm_performance",
            "bw_hair", "bw_face", "bw_health",
            "lj_kids", "rl_ayurveda"
        ]
    
    @task(10)
    def health_check(self):
        """Health check - most common."""
        self.client.get("/api/health")
    
    @task(5)
    def list_categories(self):
        """List all categories."""
        self.client.get("/api/categories")
    
    @task(3)
    def get_category(self):
        """Get specific category."""
        category = random.choice(self.categories)
        self.client.get(f"/api/categories/{category}")
    
    @task(5)
    def get_alerts(self):
        """Get alerts - common operation."""
        self.client.get("/api/radar/alerts")
    
    @task(3)
    def get_alerts_filtered(self):
        """Get filtered alerts."""
        urgency = random.choice(["low", "medium", "high", "critical"])
        self.client.get(f"/api/radar/alerts?urgency={urgency}")
    
    @task(3)
    def get_suggestions(self):
        """Get suggestions."""
        self.client.get("/api/radar/suggestions")
    
    @task(2)
    def list_reports(self):
        """List reports."""
        self.client.get("/api/reports")
    
    @task(1)
    def create_report(self):
        """Create a report - less common, heavier operation."""
        category = random.choice(self.categories)
        self.client.post(
            "/api/reports",
            json={"category": category, "max_pages": 2}
        )
    
    @task(1)
    def start_radar_scan(self):
        """Start radar scan - least common, heaviest operation."""
        categories = random.sample(self.categories, k=random.randint(1, 3))
        self.client.post(
            "/api/radar/scan",
            json={"categories": categories, "max_signals": 50}
        )


class HeavyAPIUser(HttpUser):
    """
    Simulates heavy API usage for stress testing.
    """
    
    wait_time = between(0.5, 1)
    
    def on_start(self):
        """Seed demo data."""
        self.client.post("/api/demo/seed")
    
    @task(1)
    def burst_health_checks(self):
        """Rapid health checks."""
        for _ in range(10):
            self.client.get("/api/health")
    
    @task(1)
    def burst_alerts(self):
        """Rapid alert fetches."""
        for _ in range(5):
            self.client.get("/api/radar/alerts?limit=50")
    
    @task(1)
    def concurrent_reports(self):
        """Create multiple reports."""
        categories = ["mm_hair", "bw_hair", "lj_kids"]
        for cat in categories:
            self.client.post("/api/reports", json={"category": cat})


# ══════════════════════════════════════════════════════════════════════════════
# STANDALONE LOAD TEST (without locust)
# ══════════════════════════════════════════════════════════════════════════════

import asyncio
import time
import statistics
from concurrent.futures import ThreadPoolExecutor
import requests


def run_simple_load_test(
    base_url: str = "http://localhost:8000",
    num_requests: int = 100,
    concurrency: int = 10,
):
    """
    Simple load test without locust dependency.
    
    Args:
        base_url: API base URL
        num_requests: Total number of requests
        concurrency: Number of concurrent workers
    """
    results = {
        "success": 0,
        "failure": 0,
        "latencies": [],
    }
    
    def make_request(endpoint: str):
        start = time.time()
        try:
            response = requests.get(f"{base_url}{endpoint}", timeout=10)
            latency = (time.time() - start) * 1000  # ms
            if response.status_code == 200:
                results["success"] += 1
                results["latencies"].append(latency)
            else:
                results["failure"] += 1
        except Exception:
            results["failure"] += 1
    
    endpoints = [
        "/api/health",
        "/api/categories",
        "/api/radar/alerts",
        "/api/radar/suggestions",
        "/api/reports",
    ]
    
    print(f"Running load test: {num_requests} requests, {concurrency} concurrent")
    print(f"Target: {base_url}")
    print("-" * 50)
    
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        for i in range(num_requests):
            endpoint = endpoints[i % len(endpoints)]
            executor.submit(make_request, endpoint)
    
    total_time = time.time() - start_time
    
    # Calculate statistics
    if results["latencies"]:
        avg_latency = statistics.mean(results["latencies"])
        p50 = statistics.median(results["latencies"])
        p95 = sorted(results["latencies"])[int(len(results["latencies"]) * 0.95)]
        p99 = sorted(results["latencies"])[int(len(results["latencies"]) * 0.99)]
    else:
        avg_latency = p50 = p95 = p99 = 0
    
    rps = num_requests / total_time
    
    print(f"\nResults:")
    print(f"  Total requests: {num_requests}")
    print(f"  Success: {results['success']}")
    print(f"  Failure: {results['failure']}")
    print(f"  Success rate: {results['success']/num_requests*100:.1f}%")
    print(f"\nPerformance:")
    print(f"  Total time: {total_time:.2f}s")
    print(f"  Requests/sec: {rps:.1f}")
    print(f"  Avg latency: {avg_latency:.1f}ms")
    print(f"  P50 latency: {p50:.1f}ms")
    print(f"  P95 latency: {p95:.1f}ms")
    print(f"  P99 latency: {p99:.1f}ms")
    
    return results


if __name__ == "__main__":
    import sys
    
    url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    run_simple_load_test(url, num_requests=200, concurrency=20)
