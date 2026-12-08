"""CLI smoke tests."""

import json

from miles201_agent_bridge._cli import main


def _json_from_stdout(capsys):
    return json.loads(capsys.readouterr().out)


def test_cli_delegate_outputs_recommendation(capsys):
    assert main(["delegate", "write", "a", "simple", "summary"]) == 0
    data = _json_from_stdout(capsys)
    assert data["recommended_model"] in {"haiku", "sonnet", "opus"}
    assert data["recommended_partner"] in {"ollama", "gemini", "gpt", "human"}


def test_cli_partners_add_and_list(tmp_path, capsys):
    data_dir = str(tmp_path)
    assert main([
        "--data-dir", data_dir,
        "partners", "add", "gemini",
        "--cost-tier", "free",
        "--status", "online",
    ]) == 0
    created = _json_from_stdout(capsys)
    assert created["created"] is True

    assert main(["--data-dir", data_dir, "partners", "list"]) == 0
    partners = _json_from_stdout(capsys)
    assert partners[0]["name"] == "gemini"


def test_cli_status_uses_data_dir(tmp_path, capsys):
    assert main(["--data-dir", str(tmp_path), "status"]) == 0
    data = _json_from_stdout(capsys)
    assert data["name"] == "201miles-agent-bridge"
    assert data["data_dir"] == str(tmp_path.resolve())


def test_cli_delegate_respects_registered_partner_availability(tmp_path, capsys):
    data_dir = str(tmp_path)
    assert main([
        "--data-dir", data_dir,
        "partners", "add", "gemini",
        "--cost-tier", "free",
        "--status", "offline",
    ]) == 0
    _json_from_stdout(capsys)

    assert main([
        "--data-dir", data_dir,
        "delegate", "analyze", "this", "report",
    ]) == 0
    decision = _json_from_stdout(capsys)

    assert decision["recommended_partner"] == "human"
    assert decision["reasoning"]["registry_override"] == "no-active-partner"
