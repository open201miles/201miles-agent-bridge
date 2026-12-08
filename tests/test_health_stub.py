"""Health-check stub tests — no network required."""

from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from miles201_agent_bridge.config import BridgeConfig
from miles201_agent_bridge.communication import CommunicationExecutor
from miles201_agent_bridge.models import PartnerStatus


@pytest.fixture
def executor(tmp_path: Path) -> CommunicationExecutor:
    cfg = BridgeConfig(data_dir=tmp_path)
    return CommunicationExecutor(cfg)


def test_health_check_unknown_partner(executor):
    status = executor.health_check("nonexistent")
    assert status == PartnerStatus.UNKNOWN


def test_health_check_ollama_offline_when_unreachable(executor):
    # Patch urlopen to raise ConnectionRefusedError
    with patch("miles201_agent_bridge.communication.urllib.request.urlopen") as mock_open:
        mock_open.side_effect = ConnectionRefusedError("refused")
        status = executor.health_check("ollama")
    assert status == PartnerStatus.OFFLINE


def test_health_check_ollama_online_when_reachable(executor):
    mock_resp = MagicMock()
    mock_resp.status = 200
    mock_resp.__enter__ = lambda s: s
    mock_resp.__exit__ = MagicMock(return_value=False)
    with patch("miles201_agent_bridge.communication.urllib.request.urlopen",
               return_value=mock_resp):
        status = executor.health_check("ollama")
    assert status == PartnerStatus.ONLINE


def test_health_check_all_returns_dict(executor):
    with patch("miles201_agent_bridge.communication.urllib.request.urlopen") as mock_open:
        mock_open.side_effect = Exception("no network")
        result = executor.health_check_all()
    assert isinstance(result, dict)
    assert "ollama" in result
    assert "pubmed" in result


def test_route_no_match_goes_to_user(executor):
    result = executor.route("zzzzz")
    assert result.routed_to == "user"
    assert result.success is True


def test_route_ollama_keyword_detected(executor):
    detections = executor.detect_partners("run local llm offline with ollama")
    names = [d.partner_name for d in detections]
    assert "ollama" in names


def test_route_writes_to_outbox_for_unknown_partner(executor, tmp_path):
    result = executor._route_to_outbox("custom_partner", "hello")
    assert result.success is True
    outbox = tmp_path / "outbox"
    files = list(outbox.glob("custom_partner_*.json"))
    assert len(files) == 1


def test_route_keeps_messages_created_in_same_second(executor, tmp_path):
    with patch("time.time", return_value=1_700_000_000):
        first = executor._route_to_outbox("custom_partner", "first")
        second = executor._route_to_outbox("custom_partner", "second")

    assert first.response != second.response
    files = list((tmp_path / "outbox").glob("custom_partner_*.json"))
    assert len(files) == 2


@pytest.mark.parametrize("partner", ["../../outside", r"..\..\outside", "*"])
def test_route_rejects_partner_path_traversal(executor, partner):
    with pytest.raises(ValueError, match="partner name"):
        executor.route("hello", preferred_partner=partner)
