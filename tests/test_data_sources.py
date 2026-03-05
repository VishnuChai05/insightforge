"""
Project Prism — Data Source Verification Script

Tests all data sources and scan configurations to verify they work correctly.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi.testclient import TestClient
from api.index import app

client = TestClient(app)

def test_sources_status():
    """Test sources status endpoint."""
    print("=" * 60)
    print("Testing /api/sources/status...")
    print("=" * 60)
    
    response = client.get('/api/sources/status')
    assert response.status_code == 200
    data = response.json()
    
    print(f"Total sources: {data['total_sources']}")
    print(f"Active sources: {data['active_sources']}")
    print(f"Registry sources: {data['registry_sources']}")
    print()
    
    for source in data['sources']:
        status = "✓" if source['status'] == 'active' else "○"
        print(f"  {status} {source['id']}: {source['name']} ({source['type']})")
    
    return data


def test_scan_config():
    """Test scan configuration endpoint."""
    print()
    print("=" * 60)
    print("Testing /api/scan/config...")
    print("=" * 60)
    
    response = client.get('/api/scan/config')
    assert response.status_code == 200
    config = response.json()
    
    print("Scan depths:")
    for depth in config['scan_depths']:
        print(f"  - {depth['id']}: {depth['label']} ({depth['description']})")
    
    print("\nEnabled sources:")
    enabled = [s for s in config['sources'] if s.get('enabled')]
    for source in enabled:
        print(f"  - {source['id']}: {source['label']}")
    
    print(f"\nTotal categories: {len(config['categories'])}")
    
    return config


def test_scan_all_sources():
    """Test scan with all available sources."""
    print()
    print("=" * 60)
    print("Testing scan with multiple sources...")
    print("=" * 60)
    
    response = client.post('/api/radar/scan', json={
        'categories': ['mm_hair', 'bw_face', 'lj_kids'],
        'include_sources': ['reddit', 'youtube', 'quora', 'healthforums'],
        'max_signals': 100,
        'scan_depth': 'standard'
    })
    
    assert response.status_code == 200
    scan_result = response.json()
    
    print(f"Scan status: {scan_result['status']}")
    print(f"Alerts found: {scan_result['alerts_found']}")
    print(f"Suggestions generated: {scan_result['suggestions_generated']}")
    print(f"Categories scanned: {scan_result['categories_scanned']}")
    print(f"Sources scanned: {scan_result['sources_scanned']}")
    
    # Verify alerts were created
    alerts_response = client.get('/api/radar/alerts')
    alerts = alerts_response.json()
    print(f"\nAlerts retrieved: {len(alerts)}")
    
    if alerts:
        print("\nSample alert:")
        alert = alerts[0]
        print(f"  Title: {alert.get('title', 'N/A')}")
        print(f"  Type: {alert.get('opportunity_type', 'N/A')}")
        print(f"  Urgency: {alert.get('urgency', 'N/A')}")
        print(f"  Sources: {alert.get('sources', [])}")
    
    return scan_result


def test_all_data_sources():
    """Test each data source individually."""
    print()
    print("=" * 60)
    print("Testing all data sources individually...")
    print("=" * 60)
    
    response = client.get('/api/sources/test-all?category=mm_hair')
    assert response.status_code == 200
    test_results = response.json()
    
    print(f"Total tested: {test_results['total_tested']}")
    print(f"Successful: {test_results['successful']}")
    print(f"Failed: {test_results['failed']}")
    print()
    
    for r in test_results['results']:
        status = "✓" if r['status'] == 'success' else "✗"
        count = r.get('results_count', 'N/A')
        print(f"  {status} {r['source']}: {count} results")
        
        if r['status'] == 'success' and r.get('sample_results'):
            sample = r['sample_results'][0]
            text_preview = sample.get('text', '')[:50] + '...' if sample.get('text') else 'N/A'
            print(f"      Sample: {text_preview}")
    
    return test_results


def _test_individual_source(source_id: str, category: str = "mm_hair"):
    """Test a specific data source (helper function, not a pytest test)."""
    print()
    print(f"Testing source: {source_id}")
    print("-" * 40)
    
    response = client.post(f'/api/sources/test/{source_id}?category={category}')
    result = response.json()
    
    print(f"Status: {result['status']}")
    print(f"Message: {result.get('message', 'N/A')}")
    
    if result.get('results_count'):
        print(f"Results: {result['results_count']}")
    
    return result


def test_scan_with_different_depths():
    """Test scans with different depth settings."""
    print()
    print("=" * 60)
    print("Testing different scan depths...")
    print("=" * 60)
    
    depths = ['quick', 'standard', 'deep', 'comprehensive']
    
    for depth in depths:
        response = client.post('/api/radar/scan', json={
            'categories': ['mm_hair'],
            'include_sources': ['reddit', 'amazon'],
            'max_signals': 50,
            'scan_depth': depth
        })
        result = response.json()
        print(f"  {depth}: {result['alerts_found']} alerts")
    
    return True


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("PROJECT PRISM - DATA SOURCE VERIFICATION")
    print("=" * 60 + "\n")
    
    # Run all tests
    sources_status = test_sources_status()
    scan_config = test_scan_config()
    scan_result = test_scan_all_sources()
    test_scan_with_different_depths()
    test_all_results = test_all_data_sources()
    
    print()
    print("=" * 60)
    print("VERIFICATION COMPLETE")
    print("=" * 60)
    print(f"✓ Sources configured: {sources_status['total_sources']}")
    print(f"✓ Sources active: {sources_status['active_sources']}")
    print(f"✓ Scan depths available: {len(scan_config['scan_depths'])}")
    print(f"✓ Alerts generated: {scan_result['alerts_found']}")
    print(f"✓ Data sources tested: {test_all_results['total_tested']}")
    print(f"✓ Successful tests: {test_all_results['successful']}")
