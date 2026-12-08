"""ComplexityScorer unit tests."""

import pytest
from miles201_agent_bridge.delegation import ComplexityScorer
from miles201_agent_bridge.models import TokenZone


@pytest.fixture
def scorer() -> ComplexityScorer:
    return ComplexityScorer()


def test_simple_task_low_score(scorer):
    score, _ = scorer.score("list all users")
    assert score < 50


def test_complex_task_high_score(scorer):
    score, _ = scorer.score(
        "implement a distributed microservices architecture with kubernetes and terraform"
    )
    assert score > 60


def test_very_complex_score_capped_at_100(scorer):
    score, _ = scorer.score("migrate full system enterprise production security audit " * 5)
    assert score <= 100


def test_score_zero_min(scorer):
    score, _ = scorer.score("list")
    assert score >= 0


def test_breakdown_contains_expected_keys(scorer):
    _, breakdown = scorer.score("analyze and compare the results")
    assert "base" in breakdown
    assert "medium_hits" in breakdown
    assert "length_bonus" in breakdown


def test_model_haiku_for_simple(scorer):
    assert scorer.get_recommended_model(15) == "haiku"


def test_model_sonnet_for_medium(scorer):
    assert scorer.get_recommended_model(50) == "sonnet"


def test_model_opus_for_complex(scorer):
    assert scorer.get_recommended_model(70) == "opus"


def test_zone4_always_returns_human(scorer):
    partner = scorer.get_partner_recommendation(10, zone=TokenZone.ZONE_4)
    assert partner == "human"


def test_zone3_high_score_returns_human(scorer):
    partner = scorer.get_partner_recommendation(80, zone=TokenZone.ZONE_3)
    assert partner == "human"


def test_zone3_low_score_returns_ollama(scorer):
    partner = scorer.get_partner_recommendation(30, zone=TokenZone.ZONE_3)
    assert partner == "ollama"


def test_delegate_returns_delegation_result(scorer):
    result = scorer.delegate("write a simple summary")
    assert result.complexity_score >= 0
    assert result.recommended_model in ("haiku", "sonnet", "opus")
    assert result.recommended_partner in ("ollama", "gemini", "gpt", "human")
    assert result.zone == TokenZone.ZONE_1


def test_delegate_zone_override(scorer):
    result = scorer.delegate("quick task", zone=TokenZone.ZONE_4)
    assert result.recommended_partner == "human"
