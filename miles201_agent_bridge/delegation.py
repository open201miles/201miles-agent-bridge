"""
201miles-agent-bridge — ComplexityScorer + DelegationEngine
===========================================================
Scores task complexity (0–100) and recommends a model + partner.
Zone-aware: respects token-budget zones from models.TokenZone.

Ported from BACH hub/_services/delegation/complexity_scorer.py.
BACH coupling removed:
  - "from hub._services.delegation.strecken_analyse import …"
    → _STRECKEN_AVAILABLE always False; clutch noted as optional adapter
"""

from __future__ import annotations

from typing import Any

from .models import DelegationResult, TokenZone


# ---------------------------------------------------------------------------
# Keyword tables (ported verbatim from complexity_scorer.py)
# ---------------------------------------------------------------------------

SIMPLE_KEYWORDS = [
    "simple", "basic", "quick", "einfach", "kurz", "einfache",
    "summarize", "zusammenfassen", "translate", "übersetzen",
    "list", "liste", "count", "zähle",
]

MEDIUM_KEYWORDS = [
    "analyze", "analysiere", "compare", "vergleiche", "explain",
    "erkläre", "create", "erstelle", "write", "schreibe",
    "evaluate", "bewerte", "plan", "plane",
]

COMPLEX_KEYWORDS = [
    "implement", "implementiere", "develop", "entwickle",
    "architect", "design", "refactor", "refaktoriere",
    "debug", "optimize", "optimiere", "research", "recherchiere",
    "integrate", "integriere",
]

VERY_COMPLEX_KEYWORDS = [
    "migrate", "migriere", "full system", "ganzes system",
    "enterprise", "production", "produktiv", "security audit",
    "performance optimization", "machine learning", "ml", "ai pipeline",
]

CODE_INDICATORS = [
    "```", "def ", "class ", "function", "algorithm", "sql",
    "python", "javascript", "typescript", "json", "yaml",
    "dockerfile", "kubernetes", "terraform",
]

MULTI_STEP_INDICATORS = [
    "then", "dann", "after that", "danach", "step", "schritt",
    "first", "zuerst", "finally", "abschließend", "moreover",
    "additionally", "außerdem",
]


class ComplexityScorer:
    """Score task complexity and recommend a model + partner.

    Example::

        scorer = ComplexityScorer()
        score, breakdown = scorer.score("Erstelle eine REST-API mit Authentication")
        result = scorer.delegate("Erstelle eine REST-API", zone=TokenZone.ZONE_1)
    """

    def score(self, text: str) -> tuple[int, dict[str, Any]]:
        """Return (score 0–100, breakdown dict)."""
        text_lower = text.lower()
        base_score = 20
        breakdown: dict[str, Any] = {
            "base": base_score,
            "simple_hits": [],
            "medium_hits": [],
            "complex_hits": [],
            "very_complex_hits": [],
            "code_indicators": [],
            "multi_step": [],
            "length_bonus": 0,
        }

        # Keyword contributions
        for kw in SIMPLE_KEYWORDS:
            if kw in text_lower:
                breakdown["simple_hits"].append(kw)
                base_score -= 5

        for kw in MEDIUM_KEYWORDS:
            if kw in text_lower:
                breakdown["medium_hits"].append(kw)
                base_score += 10

        for kw in COMPLEX_KEYWORDS:
            if kw in text_lower:
                breakdown["complex_hits"].append(kw)
                base_score += 20

        for kw in VERY_COMPLEX_KEYWORDS:
            if kw in text_lower:
                breakdown["very_complex_hits"].append(kw)
                base_score += 35

        for ind in CODE_INDICATORS:
            if ind in text_lower:
                breakdown["code_indicators"].append(ind)
                base_score += 15

        for ind in MULTI_STEP_INDICATORS:
            if ind in text_lower:
                breakdown["multi_step"].append(ind)
                base_score += 8

        # Length bonus
        word_count = len(text.split())
        length_bonus = min(20, word_count // 10)
        breakdown["length_bonus"] = length_bonus
        base_score += length_bonus

        final_score = max(0, min(100, base_score))
        return final_score, breakdown

    def get_recommended_model(self, score: int) -> str:
        """Map complexity score to a model tier."""
        if score < 30:
            return "haiku"
        if score < 65:
            return "sonnet"
        return "opus"

    def get_partner_recommendation(
        self, score: int, zone: TokenZone = TokenZone.ZONE_1
    ) -> str:
        """Recommend a partner name based on score and current token zone."""
        # Zone 4: human escalation always wins
        if zone == TokenZone.ZONE_4:
            return "human"

        # Zone 3: local only
        if zone == TokenZone.ZONE_3:
            return "ollama" if score < 70 else "human"

        # Zone 2: cost-efficient
        if zone == TokenZone.ZONE_2:
            if score < 40:
                return "ollama"
            if score < 70:
                return "gemini"  # free/low tier
            return "human"

        # Zone 1: anything goes
        if score < 30:
            return "ollama"
        if score < 60:
            return "gemini"
        if score < 85:
            return "gpt"
        return "human"

    def delegate(
        self, text: str, zone: TokenZone = TokenZone.ZONE_1
    ) -> DelegationResult:
        """Full delegation decision: score → model → partner."""
        score, breakdown = self.score(text)
        model = self.get_recommended_model(score)
        partner = self.get_partner_recommendation(score, zone)
        return DelegationResult(
            complexity_score=score,
            recommended_model=model,
            recommended_partner=partner,
            zone=zone,
            reasoning={
                "score": score,
                "model": model,
                "partner": partner,
                "zone": zone.name,
            },
            breakdown=breakdown,
        )


# ---------------------------------------------------------------------------
# Optional clutch adapter note
# ---------------------------------------------------------------------------
# clutch (201miles-agent-bridge sibling module) provides a richer StreckenAnalyse
# engine for task profiling.  To use it:
#
#   from clutch.strecken_analyse import analysiere_task   # optional import
#   profil = analysiere_task(text)
#   # map profil.komplexitaet (0-100) to ComplexityScorer.get_recommended_model()
#
# This module intentionally does NOT import clutch to stay standalone.
