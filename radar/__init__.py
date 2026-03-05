"""
Project Prism — Opportunity Radar Module

Real-time detection of market opportunities from forum discussions.
Monitors pain points, ingredient trends, and technology innovations.
"""

from radar.signal_detector import SignalDetector
from radar.brand_matcher import BrandMatcher
from radar.suggestion_generator import SuggestionGenerator
from radar.opportunity_radar import (
    OpportunityRadar,
    scan_for_opportunities,
    quick_opportunity_check,
)

__all__ = [
    "SignalDetector",
    "BrandMatcher",
    "SuggestionGenerator",
    "OpportunityRadar",
    "scan_for_opportunities",
    "quick_opportunity_check",
]
