"""Interaction protocol safety and durability tests."""

from unittest.mock import patch

import pytest

from miles201_agent_bridge import BridgeConfig, InteractionProtocol, __version__
from miles201_agent_bridge.protocol import BridgeIdentity, JsonFileBackend


def test_send_request_keeps_messages_created_in_same_second(tmp_path):
    protocol = InteractionProtocol(BridgeConfig(data_dir=tmp_path))

    with patch("miles201_agent_bridge.protocol.time.time", return_value=1_700_000_000):
        first = protocol.send_request("gemini", {"task": "first"})
        second = protocol.send_request("gemini", {"task": "second"})

    assert first != second
    assert first.exists()
    assert second.exists()


@pytest.mark.parametrize("partner", ["../../outside", r"..\..\outside", "*"])
def test_protocol_rejects_partner_path_traversal(tmp_path, partner):
    protocol = InteractionProtocol(BridgeConfig(data_dir=tmp_path))

    with pytest.raises(ValueError, match="partner name"):
        protocol.send_request(partner, {"task": "escape"})
    with pytest.raises(ValueError, match="partner name"):
        protocol.receive_response(partner)
    with pytest.raises(ValueError, match="partner name"):
        protocol.handshake(partner)


def test_identity_uses_package_version():
    identity = BridgeIdentity(instance_id="test")
    assert identity.version == __version__


def test_handshake_is_pending_until_remote_confirmation(tmp_path):
    protocol = InteractionProtocol(BridgeConfig(data_dir=tmp_path))

    result = protocol.handshake("gemini")

    assert result.accepted is False
    assert result.reason == "handshake pending remote confirmation"


def test_json_backend_keeps_previous_store_when_atomic_replace_fails(tmp_path, monkeypatch):
    backend = JsonFileBackend(tmp_path)
    backend.save_lessons([{"text": "bestehende Lektion"}])

    def fail_replace(self, target):
        raise OSError("simulated replacement failure")

    monkeypatch.setattr(type(tmp_path), "replace", fail_replace)
    with pytest.raises(OSError, match="simulated replacement failure"):
        backend.save_lessons([{"text": "neue Lektion"}])

    assert backend.load_lessons() == [{"text": "bestehende Lektion"}]
    assert not list(tmp_path.glob(".lessons.json.*.tmp"))
