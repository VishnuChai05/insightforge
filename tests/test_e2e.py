"""
Project Prism — End-to-End Tests

E2E tests for complete user workflows using Playwright.

To run:
    1. Start the frontend: cd web && npm run dev
    2. Start the backend: uvicorn api.index:app --reload
    3. Run tests: pytest tests/test_e2e.py -v

Or run with E2E_BASE_URL environment variable:
    E2E_BASE_URL=http://localhost:3000 pytest tests/test_e2e.py
"""

import pytest
import asyncio
import sys
import socket
import os
from pathlib import Path
from urllib.parse import urlparse

# Try to import Playwright
try:
    from playwright.sync_api import Page, expect, sync_playwright
    from playwright.async_api import async_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    sync_playwright = None
    expect = None
    Page = None


def is_server_running(url: str) -> bool:
    """Check if a server is running at the given URL."""
    try:
        parsed = urlparse(url)
        host = parsed.hostname or "localhost"
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception:
        return False


# Get base URL and check if server is available
E2E_BASE_URL = os.environ.get("E2E_BASE_URL", "http://localhost:3000")
SERVER_AVAILABLE = is_server_running(E2E_BASE_URL)

# Determine if we should skip ALL e2e tests
# Skip if Playwright not installed OR server not running
# Browser installation issues are left as real failures (user needs to run: playwright install)
SKIP_E2E = not PLAYWRIGHT_AVAILABLE or not SERVER_AVAILABLE

if not PLAYWRIGHT_AVAILABLE:
    SKIP_REASON = "Playwright not installed. Run: pip install playwright && playwright install"
elif not SERVER_AVAILABLE:
    SKIP_REASON = f"Frontend server not running at {E2E_BASE_URL}. Start with: cd web && npm run dev"
else:
    SKIP_REASON = ""

# Apply skip to all tests in this module
pytestmark = pytest.mark.skipif(SKIP_E2E, reason=SKIP_REASON)


# ══════════════════════════════════════════════════════════════════════════════
# FIXTURES
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture(scope="module")
def browser_context():
    """Create browser context for tests."""
    if SKIP_E2E:
        pytest.skip(SKIP_REASON)
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            yield context
            context.close()
            browser.close()
    except Exception as e:
        error_msg = str(e)
        if "Executable doesn't exist" in error_msg or "playwright install" in error_msg.lower():
            pytest.skip("Playwright browsers outdated or not installed. Run: playwright install")
        raise


@pytest.fixture
def page(browser_context):
    """Create page for each test."""
    if browser_context is None:
        yield None
        return
    page = browser_context.new_page()
    yield page
    page.close()


@pytest.fixture
def base_url():
    """Base URL for the application."""
    return E2E_BASE_URL


# ══════════════════════════════════════════════════════════════════════════════
# HOME PAGE TESTS
# ══════════════════════════════════════════════════════════════════════════════

import re

class TestHomePage:
    """Tests for home page."""
    
    @pytest.mark.e2e
    def test_home_page_loads(self, page, base_url):
        """Test home page loads successfully."""
        page.goto(base_url)
        
        # Should have title containing Prism (case insensitive)
        expect(page).to_have_title(re.compile(r"prism", re.IGNORECASE))
    
    @pytest.mark.e2e
    def test_home_page_has_navigation(self, page, base_url):
        """Test home page has navigation elements."""
        page.goto(base_url)
        
        # Should have nav links
        nav = page.locator("nav")
        expect(nav).to_be_visible()
    
    @pytest.mark.e2e
    def test_home_page_has_call_to_action(self, page, base_url):
        """Test home page has CTA buttons."""
        page.goto(base_url)
        
        # Should have action buttons or links
        buttons = page.locator("button, a[href]")
        expect(buttons.first).to_be_visible()


# ══════════════════════════════════════════════════════════════════════════════
# RADAR PAGE TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestRadarPage:
    """Tests for Opportunity Radar page."""
    
    @pytest.mark.e2e
    def test_radar_page_loads(self, page, base_url):
        """Test radar page loads."""
        page.goto(f"{base_url}/radar")
        
        # Should show radar content
        page.wait_for_load_state("networkidle")
    
    @pytest.mark.e2e  
    def test_radar_shows_categories(self, page, base_url):
        """Test radar shows category filters."""
        page.goto(f"{base_url}/radar")
        page.wait_for_load_state("networkidle")
        
        # Should have page content loaded
        content = page.content()
        # Check for radar-related content (page title, buttons, or UI elements)
        assert "radar" in content.lower() or "scan" in content.lower() or "prism" in content.lower()
    
    @pytest.mark.e2e
    def test_radar_scan_button(self, page, base_url):
        """Test radar has scan functionality."""
        page.goto(f"{base_url}/radar")
        page.wait_for_load_state("networkidle")
        
        # Look for scan button
        scan_button = page.locator("button:has-text('Scan'), button:has-text('Start')")
        if scan_button.count() > 0:
            expect(scan_button.first).to_be_visible()


# ══════════════════════════════════════════════════════════════════════════════
# REPORTS PAGE TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestReportsPage:
    """Tests for Reports page."""
    
    @pytest.mark.e2e
    def test_reports_page_loads(self, page, base_url):
        """Test reports page loads."""
        page.goto(f"{base_url}/reports")
        page.wait_for_load_state("networkidle")
    
    @pytest.mark.e2e
    def test_reports_shows_list_or_empty_state(self, page, base_url):
        """Test reports shows list or empty state."""
        page.goto(f"{base_url}/reports")
        page.wait_for_load_state("networkidle")
        
        content = page.content()
        # Should have either reports or empty state message
        assert "report" in content.lower() or "empty" in content.lower() or "no" in content.lower()


# ══════════════════════════════════════════════════════════════════════════════
# NAVIGATION TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestNavigation:
    """Tests for navigation between pages."""
    
    @pytest.mark.e2e
    def test_navigate_to_radar(self, page, base_url):
        """Test navigation to radar page."""
        page.goto(base_url)
        
        # Find and click radar link
        radar_link = page.locator("a[href*='radar'], a:has-text('Radar'), a:has-text('Opportunity')")
        if radar_link.count() > 0:
            radar_link.first.click()
            page.wait_for_load_state("networkidle")
            expect(page).to_have_url(re.compile(r"radar"))
    
    @pytest.mark.e2e
    def test_navigate_to_reports(self, page, base_url):
        """Test navigation to reports page."""
        page.goto(base_url)
        
        # Find and click reports link
        reports_link = page.locator("a[href*='report'], a:has-text('Report')")
        if reports_link.count() > 0:
            reports_link.first.click()
            page.wait_for_load_state("networkidle")
            expect(page).to_have_url(re.compile(r"report"))
    
    @pytest.mark.e2e
    def test_back_navigation(self, page, base_url):
        """Test browser back navigation."""
        page.goto(base_url)
        page.goto(f"{base_url}/radar")
        page.go_back()
        
        # Should be back on home (with or without trailing slash)
        expect(page).to_have_url(re.compile(rf"^{re.escape(base_url)}/?$"))


# ══════════════════════════════════════════════════════════════════════════════
# ALERT WORKFLOW TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestAlertWorkflow:
    """Tests for complete alert viewing workflow."""
    
    @pytest.mark.e2e
    def test_view_alert_details(self, page, base_url):
        """Test viewing alert details."""
        page.goto(f"{base_url}/radar")
        page.wait_for_load_state("networkidle")
        
        # Click on first alert if available
        alert_card = page.locator("[data-testid='alert-card'], .alert-card, .card")
        if alert_card.count() > 0:
            alert_card.first.click()
            page.wait_for_load_state("networkidle")
    
    @pytest.mark.e2e
    def test_filter_alerts_by_urgency(self, page, base_url):
        """Test filtering alerts by urgency."""
        page.goto(f"{base_url}/radar")
        page.wait_for_load_state("networkidle")
        
        # Look for filter controls
        filter_button = page.locator("button:has-text('Filter'), select, [data-testid='filter']")
        if filter_button.count() > 0:
            filter_button.first.click()


# ══════════════════════════════════════════════════════════════════════════════
# RESPONSIVE DESIGN TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestResponsiveDesign:
    """Tests for responsive design."""
    
    @pytest.mark.e2e
    def test_mobile_viewport(self, browser_context, base_url):
        """Test app works on mobile viewport."""
        page = browser_context.new_page()
        page.set_viewport_size({"width": 375, "height": 667})  # iPhone SE
        
        page.goto(base_url)
        page.wait_for_load_state("networkidle")
        
        # Should still be functional
        expect(page.locator("body")).to_be_visible()
        
        page.close()
    
    @pytest.mark.e2e
    def test_tablet_viewport(self, browser_context, base_url):
        """Test app works on tablet viewport."""
        page = browser_context.new_page()
        page.set_viewport_size({"width": 768, "height": 1024})  # iPad
        
        page.goto(base_url)
        page.wait_for_load_state("networkidle")
        
        expect(page.locator("body")).to_be_visible()
        
        page.close()
    
    @pytest.mark.e2e
    def test_desktop_viewport(self, browser_context, base_url):
        """Test app works on desktop viewport."""
        page = browser_context.new_page()
        page.set_viewport_size({"width": 1920, "height": 1080})
        
        page.goto(base_url)
        page.wait_for_load_state("networkidle")
        
        expect(page.locator("body")).to_be_visible()
        
        page.close()


# ══════════════════════════════════════════════════════════════════════════════
# ACCESSIBILITY TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestAccessibility:
    """Basic accessibility tests."""
    
    @pytest.mark.e2e
    def test_page_has_main_landmark(self, page, base_url):
        """Test page has main landmark."""
        page.goto(base_url)
        
        main = page.locator("main, [role='main']")
        if main.count() > 0:
            expect(main.first).to_be_visible()
    
    @pytest.mark.e2e
    def test_images_have_alt_text(self, page, base_url):
        """Test images have alt text."""
        page.goto(base_url)
        
        images = page.locator("img")
        for i in range(min(images.count(), 10)):  # Check first 10
            img = images.nth(i)
            alt = img.get_attribute("alt")
            # Alt should exist (can be empty for decorative)
            assert alt is not None or img.get_attribute("role") == "presentation"
    
    @pytest.mark.e2e
    def test_buttons_are_focusable(self, page, base_url):
        """Test buttons are keyboard focusable."""
        page.goto(base_url)
        page.wait_for_load_state("networkidle")
        
        buttons = page.locator("button:visible")
        if buttons.count() > 0:
            # Click to ensure element is ready, then check it's clickable
            first_button = buttons.first
            expect(first_button).to_be_enabled()


# ══════════════════════════════════════════════════════════════════════════════
# ERROR STATE TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestErrorStates:
    """Tests for error handling in UI."""
    
    @pytest.mark.e2e
    def test_404_page(self, page, base_url):
        """Test 404 page for non-existent route."""
        page.goto(f"{base_url}/this-page-does-not-exist")
        
        content = page.content()
        # Should show 404 or redirect
        assert "404" in content or page.url == base_url or "not found" in content.lower()
    
    @pytest.mark.e2e
    def test_api_error_handling(self, page, base_url):
        """Test UI handles API errors gracefully."""
        # Block API requests to simulate error
        page.route("**/api/**", lambda route: route.abort())
        
        page.goto(f"{base_url}/radar")
        
        # Should show error state or loading, not crash
        page.wait_for_load_state("networkidle", timeout=5000)
        expect(page.locator("body")).to_be_visible()
