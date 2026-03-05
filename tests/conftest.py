"""
Project Prism — Pytest Configuration

Shared fixtures and configuration for all tests.
"""

import os
import sys
from pathlib import Path

import pytest

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Set test environment
os.environ.setdefault("Project Prism_ENV", "test")


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    import asyncio
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_groq_api_key(monkeypatch):
    """Set mock GROQ API key for tests."""
    monkeypatch.setenv("GROQ_API_KEY", "test_api_key_12345")


@pytest.fixture
def sample_category():
    """Sample category for testing."""
    return "mm_hair"


@pytest.fixture
def mosaic_categories():
    """All Mosaic Wellness brand categories."""
    return [
        "mm_hair", "mm_beard", "mm_nutrition", "mm_performance", "mm_skin", "mm_hygiene",
        "bw_hair", "bw_body", "bw_face", "bw_sun", "bw_health",
        "lj_kids",
        "rl_ayurveda", "rl_energy",
    ]
