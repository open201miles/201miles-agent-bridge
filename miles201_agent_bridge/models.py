"""
201miles-agent-bridge — shared data models
==========================================
Dataclasses and enums used across all bridge components.
No component imports from another component — they all import from here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


# ---------------------------------------------------------------------------
# Partner status
# ---------------------------------------------------------------------------

class PartnerStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    DEGRADED = "degraded"
    UNKNOWN = "unknown"


# ---------------------------------------------------------------------------
# Delegation zones (token-budget based)
# ---------------------------------------------------------------------------

class TokenZone(int, Enum):
    """Token-budget zones that constrain which partners may be used.

    Zone 1: 0–30 %  — all partners allowed
    Zone 2: 30–60 % — cost-efficient partners only
    Zone 3: 60–80 % — local partners only
    Zone 4: 80–100% — human escalation only
    """
    ZONE_1 = 1  # 0-30%
    ZONE_2 = 2  # 30-60%
    ZONE_3 = 3  # 60-80%
    ZONE_4 = 4  # 80-100%

    @classmethod
    def from_percent(cls, budget_percent: float) -> "TokenZone":
        if budget_percent < 30:
            return cls.ZONE_1
        if budget_percent < 60:
            return cls.ZONE_2
        if budget_percent < 80:
            return cls.ZONE_3
        return cls.ZONE_4


# ---------------------------------------------------------------------------
# Partner info
# ---------------------------------------------------------------------------

@dataclass
class PartnerInfo:
    """A registered partner agent or service."""

    id: int
    name: str
    partner_type: str          # e.g. "ai_agent", "api", "human"
    api_endpoint: str = ""
    capabilities: str = ""     # JSON or comma-separated list
    cost_tier: str = "medium"  # "free" | "low" | "medium" | "high"
    # First token-pressure zone in which this partner may be used.
    # 1 means all automated zones; 3 means Zone 3 only (Zone 4 is human-only).
    token_zone: int = 1
    priority: int = 50
    status: str = PartnerStatus.UNKNOWN.value
    success_rate: float = 0.0


# ---------------------------------------------------------------------------
# Routing / detection
# ---------------------------------------------------------------------------

@dataclass
class DetectionResult:
    """Result of pattern-based partner detection."""

    partner_name: str
    confidence: float          # 0.0 – 1.0
    matched_keywords: list[str] = field(default_factory=list)
    matched_patterns: list[str] = field(default_factory=list)
    priority: int = 50


@dataclass
class RouteResult:
    """Outcome of a routing decision."""

    routed_to: str             # partner name or "user" / "none"
    method: str                # "http" | "mcp" | "api" | "local" | "user"
    success: bool = False
    response: Any = None
    error: str = ""


# ---------------------------------------------------------------------------
# Delegation decision
# ---------------------------------------------------------------------------

@dataclass
class DelegationResult:
    """Output of a complexity-based delegation decision."""

    complexity_score: int      # 0–100
    recommended_model: str     # "haiku" | "sonnet" | "opus"
    recommended_partner: str   # partner name or "local"
    zone: TokenZone = TokenZone.ZONE_1
    reasoning: dict[str, Any] = field(default_factory=dict)
    breakdown: dict[str, Any] = field(default_factory=dict)
