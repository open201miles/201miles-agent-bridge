"""
201miles-agent-bridge — PartnerConfigManager
============================================
Detects installed LLM agents and registers the bridge with them.
Ported from BACH hub/partner_config_manager.py.

BACH coupling removed:
  - "# BACH Integration" marker → "# 201miles-agent-bridge"
  - "[BACH_ROOT_PATH]" placeholder → "[BRIDGE_DATA_DIR]"
  - CLAUDE_MD_TEMPLATE.md external file → embedded template string
  - self.bach_root / "templates" → eliminated
"""

from __future__ import annotations

import json
import os
import re
import shutil
import uuid
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .config import BridgeConfig


# ---------------------------------------------------------------------------
# Embedded config templates (one per partner type)
# ---------------------------------------------------------------------------

_TEMPLATE_CLAUDE = """\
# 201miles-agent-bridge

## Bridge integration
- data_dir: {data_dir}
- partner_config: {partner_config}
- capabilities: {capabilities}

## Routing
Bridge-aware consumers can use this metadata for explicit routing.
Registration does not install hooks or background forwarding.
"""

_TEMPLATE_GEMINI = """\
# 201miles-agent-bridge

data_dir: {data_dir}
partner_config: {partner_config}
capabilities: {capabilities}
"""

_TEMPLATE_OLLAMA = """\
# 201miles-agent-bridge
data_dir={data_dir}
partner_config={partner_config}
"""

_TEMPLATES: dict[str, str] = {
    "claude": _TEMPLATE_CLAUDE,
    "gemini": _TEMPLATE_GEMINI,
    "ollama": _TEMPLATE_OLLAMA,
}

_END_MARKER = "# /201miles-agent-bridge"
_CAPABILITIES = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]*(?:,[A-Za-z0-9][A-Za-z0-9._-]*)*$"
)

_PARTNER_DEFAULTS: dict[str, dict[str, object]] = {
    "claude": {
        "partner_type": "ai_agent", "api_endpoint": "",
        "cost_tier": "high", "token_zone": 1, "priority": 80,
    },
    "gemini": {
        "partner_type": "ai_agent", "api_endpoint": "",
        "cost_tier": "free", "token_zone": 2, "priority": 75,
    },
    "ollama": {
        "partner_type": "local", "api_endpoint": "http://localhost:11434",
        "cost_tier": "free", "token_zone": 3, "priority": 90,
    },
}


@dataclass(frozen=True)
class ConfigEditPlan:
    """Preview or result for a partner config edit.

    The plan intentionally does not expose existing config content. Partner
    config files may contain secrets, so previews only show bridge-owned data.
    """

    partner: str
    action: str
    config_file: Path
    supported: bool
    changed: bool
    applied: bool
    reason: str
    backup_path: Optional[Path] = None
    block: str = ""
    removed_lines: int = 0

# ---------------------------------------------------------------------------
# Supported partner detection
# ---------------------------------------------------------------------------

SUPPORTED_PARTNERS: dict[str, dict[str, str]] = {
    "claude": {
        "config_dir": "~/.claude",
        "config_file": "~/CLAUDE.md",
        "marker": "# 201miles-agent-bridge",
    },
    "gemini": {
        "config_dir": "~/.gemini",
        "config_file": "~/.gemini/GEMINI.md",
        "marker": "# 201miles-agent-bridge",
    },
    "ollama": {
        "config_dir": "~/.ollama",
        "config_file": "~/.ollama/bridge.conf",
        "marker": "# 201miles-agent-bridge",
    },
}


class PartnerConfigManager:
    """Detect and register the bridge with installed LLM agent runtimes.

    Example::

        cfg = BridgeConfig()
        mgr = PartnerConfigManager(cfg)
        detected = mgr.detect_installed()
        for name in detected:
            mgr.register_partner(name)
    """

    def __init__(self, config: BridgeConfig) -> None:
        self._config = config

    # ------------------------------------------------------------------
    # Edit planning helpers
    # ------------------------------------------------------------------

    def _unsupported_plan(self, partner: str, action: str) -> ConfigEditPlan:
        return ConfigEditPlan(
            partner=partner,
            action=action,
            config_file=Path(),
            supported=False,
            changed=False,
            applied=False,
            reason="unsupported-partner",
        )

    def _build_registration_block(
        self, partner: str, capabilities: str = "routing,health-check"
    ) -> str:
        if not _CAPABILITIES.fullmatch(capabilities):
            raise ValueError(
                "capabilities must be a comma-separated list of safe identifiers"
            )
        template = _TEMPLATES.get(partner, _TEMPLATE_CLAUDE)
        partner_config_path = (
            Path(self._config.data_dir) / "partners" / partner / "partner_config.json"
        )
        body = template.format(
            data_dir=str(self._config.data_dir),
            partner_config=str(partner_config_path),
            capabilities=capabilities,
        ).rstrip()
        return f"\n\n{body}\n{_END_MARKER}\n"

    def _backup_config(self, partner: str, cfg_file: Path) -> Optional[Path]:
        if not cfg_file.exists():
            return None

        backup_dir = Path(self._config.data_dir) / "backups" / "partner-config"
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        safe_name = cfg_file.name.replace(os.sep, "_")
        backup_path = backup_dir / f"{partner}-{safe_name}-{stamp}.bak"
        counter = 1
        while backup_path.exists():
            backup_path = backup_dir / f"{partner}-{safe_name}-{stamp}-{counter}.bak"
            counter += 1
        shutil.copy2(cfg_file, backup_path)
        return backup_path

    @staticmethod
    def _atomic_write_text(path: Path, content: str) -> None:
        """Replace *path* only after a complete same-directory temp write."""
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
        try:
            tmp_path.write_text(content, encoding="utf-8")
            tmp_path.replace(path)
        finally:
            if tmp_path.exists():
                tmp_path.unlink()

    def _materialize_partner_config(
        self, partner: str, capabilities: str
    ) -> Path:
        """Create the runtime metadata file referenced by the config block."""
        config_path = (
            Path(self._config.data_dir) / "partners" / partner / "partner_config.json"
        )
        if config_path.exists():
            return config_path

        defaults = _PARTNER_DEFAULTS.get(
            partner,
            {
                "partner_type": "ai_agent", "api_endpoint": "",
                "cost_tier": "medium", "token_zone": 1, "priority": 50,
            },
        )
        payload = {
            "name": partner,
            **defaults,
            "capabilities": capabilities,
            "status": "unknown",
        }
        self._atomic_write_text(
            config_path,
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        )
        return config_path

    def _write_config(
        self, partner: str, cfg_file: Path, content: str, create_backup: bool
    ) -> Optional[Path]:
        cfg_file.parent.mkdir(parents=True, exist_ok=True)
        backup_path = self._backup_config(partner, cfg_file) if create_backup else None
        self._atomic_write_text(cfg_file, content)
        return backup_path

    def _strip_bridge_block(self, content: str, marker: str) -> tuple[str, int]:
        """Remove one complete bridge-owned block without exposing its text."""
        lines = content.splitlines(keepends=True)
        starts = [i for i, line in enumerate(lines) if line.strip() == marker]
        if not starts:
            return content, 0
        if len(starts) != 1:
            raise ValueError("ambiguous bridge block: expected exactly one start marker")

        start = starts[0]
        end = next(
            (i for i in range(start + 1, len(lines)) if lines[i].strip() == _END_MARKER),
            None,
        )
        if end is None:
            raise ValueError("bridge end marker is missing; refusing to edit config")

        remove_from = start - 1 if start > 0 and not lines[start - 1].strip() else start
        removed_lines = end - remove_from + 1
        return "".join(lines[:remove_from] + lines[end + 1:]), removed_lines

    # ------------------------------------------------------------------
    # Detection
    # ------------------------------------------------------------------

    def detect_installed(self) -> list[str]:
        """Return names of supported partners whose config dirs exist."""
        found = []
        for name, info in SUPPORTED_PARTNERS.items():
            config_dir = Path(info["config_dir"]).expanduser()
            if config_dir.exists():
                found.append(name)
        return found

    def is_registered(self, partner: str) -> bool:
        """Return True if the bridge marker already exists in the partner config."""
        info = SUPPORTED_PARTNERS.get(partner)
        if info is None:
            return False
        cfg_file = Path(info["config_file"]).expanduser()
        if not cfg_file.exists():
            return False
        content = cfg_file.read_text(encoding="utf-8", errors="ignore")
        return any(line.strip() == info["marker"] for line in content.splitlines())

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------

    def preview_registration(
        self, partner: str, capabilities: str = "routing,health-check"
    ) -> ConfigEditPlan:
        """Return the planned registration edit without touching files."""
        info = SUPPORTED_PARTNERS.get(partner)
        if info is None:
            return self._unsupported_plan(partner, "register")

        cfg_file = Path(info["config_file"]).expanduser()
        if self.is_registered(partner):
            return ConfigEditPlan(
                partner=partner,
                action="register",
                config_file=cfg_file,
                supported=True,
                changed=False,
                applied=False,
                reason="already-registered",
            )

        block = self._build_registration_block(partner, capabilities)
        return ConfigEditPlan(
            partner=partner,
            action="register",
            config_file=cfg_file,
            supported=True,
            changed=True,
            applied=False,
            reason="would-register",
            block=block,
        )

    def apply_registration(
        self,
        partner: str,
        capabilities: str = "routing,health-check",
        create_backup: bool = True,
    ) -> ConfigEditPlan:
        """Register the bridge and return a non-secret edit result."""
        plan = self.preview_registration(partner, capabilities)
        if not plan.supported or not plan.changed:
            return plan

        cfg_file = plan.config_file
        original = cfg_file.read_text(encoding="utf-8") if cfg_file.exists() else ""
        self._materialize_partner_config(partner, capabilities)
        backup_path = self._write_config(
            partner,
            cfg_file,
            original + plan.block,
            create_backup=create_backup,
        )
        return replace(plan, applied=True, reason="registered", backup_path=backup_path)

    def register_partner(
        self,
        partner: str,
        capabilities: str = "routing,health-check",
        create_backup: bool = True,
    ) -> bool:
        """Append bridge configuration to the partner's config file.

        Returns True if the config was written (or already existed).
        """
        result = self.apply_registration(
            partner,
            capabilities=capabilities,
            create_backup=create_backup,
        )
        return result.supported and (
            result.applied or result.reason == "already-registered"
        )

    def preview_deregistration(self, partner: str) -> ConfigEditPlan:
        """Return the planned deregistration edit without touching files."""
        info = SUPPORTED_PARTNERS.get(partner)
        if info is None:
            return self._unsupported_plan(partner, "deregister")

        cfg_file = Path(info["config_file"]).expanduser()
        if not cfg_file.exists():
            return ConfigEditPlan(
                partner=partner,
                action="deregister",
                config_file=cfg_file,
                supported=True,
                changed=False,
                applied=False,
                reason="config-missing",
            )

        original = cfg_file.read_text(encoding="utf-8")
        marker = info["marker"]
        if not any(line.strip() == marker for line in original.splitlines()):
            return ConfigEditPlan(
                partner=partner,
                action="deregister",
                config_file=cfg_file,
                supported=True,
                changed=False,
                applied=False,
                reason="not-registered",
            )

        new_content, removed_lines = self._strip_bridge_block(original, marker)
        return ConfigEditPlan(
            partner=partner,
            action="deregister",
            config_file=cfg_file,
            supported=True,
            changed=new_content != original,
            applied=False,
            reason="would-deregister",
            removed_lines=removed_lines,
        )

    def apply_deregistration(
        self,
        partner: str,
        create_backup: bool = True,
    ) -> ConfigEditPlan:
        """Remove the bridge block and return a non-secret edit result."""
        plan = self.preview_deregistration(partner)
        if not plan.supported or not plan.changed:
            return plan

        original = plan.config_file.read_text(encoding="utf-8")
        marker = SUPPORTED_PARTNERS[partner]["marker"]
        new_content, removed_lines = self._strip_bridge_block(original, marker)
        backup_path = self._write_config(
            partner,
            plan.config_file,
            new_content,
            create_backup=create_backup,
        )
        return replace(
            plan,
            applied=True,
            reason="deregistered",
            backup_path=backup_path,
            removed_lines=removed_lines,
        )

    def deregister_partner(self, partner: str, create_backup: bool = True) -> bool:
        """Remove the bridge block from the partner's config file.

        Returns True if a block was removed.
        """
        result = self.apply_deregistration(partner, create_backup=create_backup)
        return result.applied

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    def status_report(self) -> dict[str, dict[str, bool]]:
        """Return a status dict: {partner_name: {installed, registered}}."""
        report = {}
        for name, info in SUPPORTED_PARTNERS.items():
            installed = Path(info["config_dir"]).expanduser().exists()
            registered = self.is_registered(name) if installed else False
            report[name] = {"installed": installed, "registered": registered}
        return report
