"""
201miles-agent-bridge — BridgeConfig
===================================
Single source of truth for all runtime paths and defaults.
Inject one BridgeConfig instance per component; no component
computes paths from __file__ or hardcodes home directories.

Env-override (highest priority):
  MILES201_BRIDGE_DATA_DIR   — overrides data_dir (all subdirs follow)

Default base: ~/.201miles-agent-bridge/
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _default_base() -> Path:
    """Resolve the default base directory, honouring the env-override."""
    env = os.environ.get("MILES201_BRIDGE_DATA_DIR", "")
    if env:
        return Path(env).expanduser().resolve()
    return Path.home() / ".201miles-agent-bridge"


@dataclass
class BridgeConfig:
    """All configurable paths for the 201miles-agent-bridge runtime.

    Usage::

        cfg = BridgeConfig()                  # defaults under ~/.201miles-agent-bridge/
        cfg = BridgeConfig(data_dir=Path("/tmp/test-bridge"))  # test override
    """

    data_dir: Path = field(default_factory=_default_base)

    # Sub-directories are derived lazily so callers can still override them
    # individually after construction (e.g. cfg.db_path = tmp_path / "bridge.db").
    db_path: Path | None = None
    logs_dir: Path | None = None
    messages_dir: Path | None = None
    protocols_dir: Path | None = None
    inbox_dir: Path | None = None
    outbox_dir: Path | None = None
    workspace_dir: Path | None = None

    def __post_init__(self) -> None:
        self.data_dir = Path(self.data_dir).expanduser().resolve()
        if self.db_path is None:
            self.db_path = self.data_dir / "bridge.db"
        if self.logs_dir is None:
            self.logs_dir = self.data_dir / "logs"
        if self.messages_dir is None:
            self.messages_dir = self.data_dir / "messages"
        if self.protocols_dir is None:
            self.protocols_dir = self.data_dir / "protocols"
        if self.inbox_dir is None:
            self.inbox_dir = self.data_dir / "inbox"
        if self.outbox_dir is None:
            self.outbox_dir = self.data_dir / "outbox"
        if self.workspace_dir is None:
            self.workspace_dir = self.data_dir / "workspace"

    def ensure_dirs(self) -> None:
        """Create all runtime directories if they don't exist yet."""
        for d in (
            self.data_dir,
            self.logs_dir,
            self.messages_dir,
            self.protocols_dir,
            self.inbox_dir,
            self.outbox_dir,
            self.workspace_dir,
        ):
            assert d is not None
            Path(d).mkdir(parents=True, exist_ok=True)
