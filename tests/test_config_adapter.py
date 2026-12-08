"""Partner config adapter safety tests."""

import json

import pytest

import miles201_agent_bridge.config_adapter as config_adapter
from miles201_agent_bridge import BridgeConfig, PartnerConfigManager
from miles201_agent_bridge._cli import main


def _install_tmp_partner(monkeypatch, tmp_path, name="unit"):
    config_dir = tmp_path / f".{name}"
    config_dir.mkdir()
    config_file = config_dir / "CONFIG.md"
    monkeypatch.setitem(
        config_adapter.SUPPORTED_PARTNERS,
        name,
        {
            "config_dir": str(config_dir),
            "config_file": str(config_file),
            "marker": "# 201miles-agent-bridge",
        },
    )
    return config_file


def test_preview_registration_does_not_write(monkeypatch, tmp_path):
    config_file = _install_tmp_partner(monkeypatch, tmp_path)
    config_file.write_text("# Existing config\n", encoding="utf-8")
    manager = PartnerConfigManager(BridgeConfig(data_dir=tmp_path / "data"))

    plan = manager.preview_registration("unit")

    assert plan.changed is True
    assert plan.applied is False
    assert "# 201miles-agent-bridge" in plan.block
    assert "# /201miles-agent-bridge" in plan.block
    assert config_file.read_text(encoding="utf-8") == "# Existing config\n"


def test_register_partner_creates_backup(monkeypatch, tmp_path):
    config_file = _install_tmp_partner(monkeypatch, tmp_path)
    config_file.write_text("# Existing config\n", encoding="utf-8")
    manager = PartnerConfigManager(BridgeConfig(data_dir=tmp_path / "data"))

    result = manager.apply_registration("unit")

    assert result.applied is True
    assert result.backup_path is not None
    assert result.backup_path.exists()
    assert result.backup_path.read_text(encoding="utf-8") == "# Existing config\n"
    content = config_file.read_text(encoding="utf-8")
    assert "# 201miles-agent-bridge" in content
    assert "# /201miles-agent-bridge" in content


def test_deregister_preserves_following_top_level_section(monkeypatch, tmp_path):
    config_file = _install_tmp_partner(monkeypatch, tmp_path)
    config_file.write_text(
        "# Existing config\n\n"
        "# 201miles-agent-bridge\n\n"
        "## Bridge integration\n"
        "- data_dir: /tmp/bridge\n\n"
        "## Routing\n"
        "Incoming tasks are forwarded.\n"
        "# /201miles-agent-bridge\n"
        "# Next section\n"
        "keep this\n",
        encoding="utf-8",
    )
    manager = PartnerConfigManager(BridgeConfig(data_dir=tmp_path / "data"))

    result = manager.apply_deregistration("unit")

    assert result.applied is True
    assert result.removed_lines > 0
    content = config_file.read_text(encoding="utf-8")
    assert "# 201miles-agent-bridge" not in content
    assert "# Next section\nkeep this\n" in content
    assert result.backup_path is not None
    assert result.backup_path.exists()


def test_deregister_refuses_unterminated_bridge_block(monkeypatch, tmp_path):
    config_file = _install_tmp_partner(monkeypatch, tmp_path)
    original = (
        "# Existing config\n"
        "# 201miles-agent-bridge\n"
        "unrelated line one\n"
        "unrelated line two\n"
    )
    config_file.write_text(original, encoding="utf-8")
    manager = PartnerConfigManager(BridgeConfig(data_dir=tmp_path / "data"))

    with pytest.raises(ValueError, match="end marker"):
        manager.apply_deregistration("unit")

    assert config_file.read_text(encoding="utf-8") == original


def test_registration_materializes_referenced_partner_config(monkeypatch, tmp_path):
    config_file = _install_tmp_partner(monkeypatch, tmp_path)
    config_file.write_text("# Existing config\n", encoding="utf-8")
    data_dir = tmp_path / "data"
    manager = PartnerConfigManager(BridgeConfig(data_dir=data_dir))

    result = manager.apply_registration("unit", capabilities="routing,review")

    assert result.applied is True
    partner_config = data_dir / "partners" / "unit" / "partner_config.json"
    payload = json.loads(partner_config.read_text(encoding="utf-8"))
    assert payload["name"] == "unit"
    assert payload["capabilities"] == "routing,review"


def test_cli_config_register_preview_does_not_write(monkeypatch, tmp_path, capsys):
    config_file = _install_tmp_partner(monkeypatch, tmp_path)
    config_file.write_text("# Existing config\n", encoding="utf-8")

    assert main([
        "--data-dir", str(tmp_path / "data"),
        "config", "register", "unit", "--preview",
    ]) == 0
    data = json.loads(capsys.readouterr().out)

    assert data["changed"] is True
    assert data["applied"] is False
    assert data["reason"] == "would-register"
    assert config_file.read_text(encoding="utf-8") == "# Existing config\n"


def test_default_claude_config_targets_home_instruction_file():
    assert config_adapter.SUPPORTED_PARTNERS["claude"]["config_file"] == "~/CLAUDE.md"


def test_registration_rejects_multiline_capabilities(monkeypatch, tmp_path):
    _install_tmp_partner(monkeypatch, tmp_path)
    manager = PartnerConfigManager(BridgeConfig(data_dir=tmp_path / "data"))

    with pytest.raises(ValueError, match="capabilities"):
        manager.preview_registration(
            "unit",
            capabilities="routing\n# injected instruction",
        )
