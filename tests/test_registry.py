"""Registry CRUD + Zone-aware list tests."""

import pytest
from pathlib import Path

from miles201_agent_bridge.config import BridgeConfig
from miles201_agent_bridge.registry import PartnerRegistry
from miles201_agent_bridge.models import PartnerInfo, PartnerStatus, TokenZone


def make_partner(name: str, **kwargs) -> PartnerInfo:
    defaults = dict(
        id=0, name=name, partner_type="ai_agent",
        api_endpoint="", capabilities="",
        cost_tier="medium", token_zone=1, priority=50,
        status=PartnerStatus.ONLINE.value, success_rate=0.0,
    )
    defaults.update(kwargs)
    return PartnerInfo(**defaults)


@pytest.fixture
def registry(tmp_path: Path) -> PartnerRegistry:
    cfg = BridgeConfig(data_dir=tmp_path)
    return PartnerRegistry(cfg)


# ------------------------------------------------------------------
# Basic CRUD
# ------------------------------------------------------------------

def test_add_and_get(registry):
    p = make_partner("gemini", cost_tier="free", token_zone=1)
    new_id = registry.add(p)
    assert new_id >= 1

    fetched = registry.get("gemini")
    assert fetched is not None
    assert fetched.name == "gemini"
    assert fetched.cost_tier == "free"


def test_add_duplicate_raises(registry):
    registry.add(make_partner("gpt"))
    with pytest.raises(Exception):
        registry.add(make_partner("gpt"))  # UNIQUE constraint


def test_update(registry):
    registry.add(make_partner("ollama", priority=50))
    updated = make_partner("ollama", priority=99, cost_tier="free")
    changed = registry.update(updated)
    assert changed is True
    assert registry.get("ollama").priority == 99


def test_remove(registry):
    registry.add(make_partner("kimi"))
    assert registry.remove("kimi") is True
    assert registry.get("kimi") is None


def test_remove_nonexistent(registry):
    assert registry.remove("does-not-exist") is False


def test_list_all_sorted_by_priority(registry):
    registry.add(make_partner("a", priority=10))
    registry.add(make_partner("b", priority=90))
    registry.add(make_partner("c", priority=50))
    names = [p.name for p in registry.list_all()]
    assert names == ["b", "c", "a"]


# ------------------------------------------------------------------
# Zone-aware queries
# ------------------------------------------------------------------

def test_list_active_zone1_returns_all_online(registry):
    registry.add(make_partner("g1", cost_tier="high", token_zone=1,
                               status=PartnerStatus.ONLINE.value))
    registry.add(make_partner("g2", cost_tier="high", token_zone=1,
                               status=PartnerStatus.OFFLINE.value))
    active = registry.list_active(zone=TokenZone.ZONE_1)
    assert len(active) == 1
    assert active[0].name == "g1"


def test_list_active_zone2_low_cost_only(registry):
    registry.add(make_partner("cheap", cost_tier="free",
                               status=PartnerStatus.ONLINE.value))
    registry.add(make_partner("pricey", cost_tier="high",
                               status=PartnerStatus.ONLINE.value))
    active = registry.list_active(zone=TokenZone.ZONE_2)
    names = {p.name for p in active}
    assert "cheap" in names
    assert "pricey" not in names


def test_list_active_zone3_local_only(registry):
    registry.add(make_partner("local", partner_type="local",
                               status=PartnerStatus.ONLINE.value))
    registry.add(make_partner("remote", partner_type="ai_agent",
                               status=PartnerStatus.ONLINE.value))
    active = registry.list_active(zone=TokenZone.ZONE_3)
    names = {p.name for p in active}
    assert "local" in names
    assert "remote" not in names


def test_list_active_zone4_always_empty(registry):
    registry.add(make_partner("anyone", status=PartnerStatus.ONLINE.value))
    assert registry.list_active(zone=TokenZone.ZONE_4) == []


def test_list_active_respects_partner_token_zone(registry):
    registry.add(make_partner(
        "zone2", cost_tier="free", token_zone=2,
        status=PartnerStatus.ONLINE.value,
    ))
    registry.add(make_partner(
        "zone3", partner_type="local", cost_tier="free", token_zone=3,
        status=PartnerStatus.ONLINE.value,
    ))

    assert registry.list_active(zone=TokenZone.ZONE_1) == []
    assert [p.name for p in registry.list_active(zone=TokenZone.ZONE_2)] == ["zone2"]
    assert [p.name for p in registry.list_active(zone=TokenZone.ZONE_3)] == ["zone3"]


# ------------------------------------------------------------------
# Status + success_rate
# ------------------------------------------------------------------

def test_update_status(registry):
    registry.add(make_partner("x", status=PartnerStatus.UNKNOWN.value))
    registry.update_status("x", PartnerStatus.ONLINE)
    assert registry.get("x").status == PartnerStatus.ONLINE.value


def test_record_outcome_moves_rate(registry):
    registry.add(make_partner("y", success_rate=0.0))
    registry.record_outcome("y", success=True)
    rate = registry.get("y").success_rate
    assert rate > 0.0
