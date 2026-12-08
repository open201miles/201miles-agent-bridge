"""
201miles-agent-bridge — InteractionProtocol
==========================================
Instance-to-instance handshake, data transfer, DNA tracking.
All paths injected via BridgeConfig; no direct BACH_DB access.

Ported from BACH tools/partner_communication/interaction_protocol.py.
BACH coupling removed:
  - BACH_ROOT / BACH_DB (direct sqlite access) → StorageBackend abstraction
  - identity.json hardcoded path → config.data_dir / "identity.json"
  - SIGNATURE_FILES ["SKILL.md","bach.py"] → configurable via constructor
  - _get_default_scan_paths (hardcoded host-specific scan paths) → removed
  - _import_lessons/facts_from_db(BACH_DB) → delegate to StorageBackend
"""

from __future__ import annotations

import hashlib
import json
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Optional

from ._version import __version__
from .config import BridgeConfig
from .identifiers import new_partner_filename, validate_partner_name


# ---------------------------------------------------------------------------
# StorageBackend abstraction (replaces direct BACH_DB access)
# ---------------------------------------------------------------------------

class StorageBackend(ABC):
    """Minimal interface for persistent component storage.

    Implement this to back the protocol with bach.db, USMC memory,
    or any other store.  The default (JsonFileBackend) requires no
    dependencies and works out of the box.
    """

    @abstractmethod
    def save_lessons(self, lessons: list[dict[str, Any]]) -> None: ...

    @abstractmethod
    def load_lessons(self) -> list[dict[str, Any]]: ...

    @abstractmethod
    def save_facts(self, facts: list[dict[str, Any]]) -> None: ...

    @abstractmethod
    def load_facts(self) -> list[dict[str, Any]]: ...


class JsonFileBackend(StorageBackend):
    """Simple JSON-file based StorageBackend — zero dependencies.

    Files are stored under *data_dir*:
      data_dir/lessons.json
      data_dir/facts.json
    """

    def __init__(self, data_dir: Path) -> None:
        self._lessons_file = data_dir / "lessons.json"
        self._facts_file = data_dir / "facts.json"
        data_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _write_json_atomically(path: Path, payload: list[dict[str, Any]]) -> None:
        """Replace a JSON store only after its complete temporary write succeeds."""
        temporary_path = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
        try:
            temporary_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            temporary_path.replace(path)
        finally:
            if temporary_path.exists():
                temporary_path.unlink()

    def save_lessons(self, lessons: list[dict[str, Any]]) -> None:
        self._write_json_atomically(self._lessons_file, lessons)

    def load_lessons(self) -> list[dict[str, Any]]:
        if not self._lessons_file.exists():
            return []
        return json.loads(self._lessons_file.read_text(encoding="utf-8"))

    def save_facts(self, facts: list[dict[str, Any]]) -> None:
        self._write_json_atomically(self._facts_file, facts)

    def load_facts(self) -> list[dict[str, Any]]:
        if not self._facts_file.exists():
            return []
        return json.loads(self._facts_file.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Identity
# ---------------------------------------------------------------------------

@dataclass
class BridgeIdentity:
    """Fingerprint of this bridge installation."""

    instance_id: str
    name: str = "201miles-agent-bridge"
    version: str = __version__
    signature_files: list[str] = field(default_factory=lambda: ["SKILL.md", "module.json"])
    created_at: float = field(default_factory=time.time)
    dna: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def load_or_create(cls, identity_file: Path) -> "BridgeIdentity":
        if identity_file.exists():
            data = json.loads(identity_file.read_text(encoding="utf-8"))
            return cls(**data)
        import uuid
        identity = cls(instance_id=str(uuid.uuid4()))
        identity.save(identity_file)
        return identity

    def save(self, identity_file: Path) -> None:
        identity_file.parent.mkdir(parents=True, exist_ok=True)
        identity_file.write_text(
            json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8"
        )


# ---------------------------------------------------------------------------
# Protocol
# ---------------------------------------------------------------------------

@dataclass
class HandshakeResult:
    partner: str
    accepted: bool
    reason: str = ""
    remote_identity: dict[str, Any] = field(default_factory=dict)


class InteractionProtocol:
    """Manages the full lifecycle of instance-to-instance communication.

    Example::

        cfg = BridgeConfig()
        proto = InteractionProtocol(cfg)
        result = proto.handshake("gemini", remote_info={"name": "gemini-agent"})
        proto.send_request("gemini", {"task": "summarise", "text": "..."})
    """

    LEARNABLE_COMPONENTS = ["lessons", "facts", "skills", "templates"]

    def __init__(
        self,
        config: BridgeConfig,
        storage: Optional[StorageBackend] = None,
    ) -> None:
        self._config = config
        config.ensure_dirs()

        identity_file = Path(config.data_dir) / "identity.json"  # type: ignore[arg-type]
        self._identity = BridgeIdentity.load_or_create(identity_file)

        self._storage = storage or JsonFileBackend(Path(config.data_dir))  # type: ignore[arg-type]

        self._inbox = Path(config.inbox_dir)   # type: ignore[arg-type]
        self._outbox = Path(config.outbox_dir)  # type: ignore[arg-type]
        self._protocols_dir = Path(config.protocols_dir)  # type: ignore[arg-type]

    # ------------------------------------------------------------------
    # 1. Handshake
    # ------------------------------------------------------------------

    def handshake(
        self, partner: str, remote_info: Optional[dict[str, Any]] = None
    ) -> HandshakeResult:
        """Initiate a handshake with *partner*."""
        partner = validate_partner_name(partner)
        hs_file = self._protocols_dir / f"handshake_{partner}.json"
        hs_file.parent.mkdir(parents=True, exist_ok=True)
        hs_payload = {
            "from": self._identity.instance_id,
            "to": partner,
            "ts": time.time(),
            "identity": asdict(self._identity),
        }
        hs_file.write_text(json.dumps(hs_payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return HandshakeResult(
            partner=partner,
            accepted=False,
            reason="handshake pending remote confirmation",
            remote_identity=remote_info or {},
        )

    # ------------------------------------------------------------------
    # 2. Compare / 3. Request / 4. Transfer
    # ------------------------------------------------------------------

    def compare_versions(self, partner: str) -> dict[str, Any]:
        """Compare local component versions with a partner (stub)."""
        return {
            "local": self._identity.dna,
            "partner": partner,
            "status": "comparison_stub",
        }

    def send_request(self, partner: str, payload: dict[str, Any]) -> Path:
        """Write a request JSON to the outbox for *partner*."""
        partner = validate_partner_name(partner)
        self._outbox.mkdir(parents=True, exist_ok=True)
        ts = int(time.time())
        out_file = self._outbox / new_partner_filename(partner, "_request.json")
        envelope = {
            "from": self._identity.instance_id,
            "to": partner,
            "ts": ts,
            "payload": payload,
        }
        out_file.write_text(json.dumps(envelope, ensure_ascii=False, indent=2), encoding="utf-8")
        return out_file

    def receive_response(self, partner: str) -> list[dict[str, Any]]:
        """Collect all pending inbox files from *partner*."""
        partner = validate_partner_name(partner)
        self._inbox.mkdir(parents=True, exist_ok=True)
        results = []
        for f in sorted(self._inbox.glob(f"{partner}_*.json")):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                results.append(data)
            except Exception:
                pass
        return results

    # ------------------------------------------------------------------
    # 5. Receipt / 6. Import
    # ------------------------------------------------------------------

    def import_lessons(self, new_lessons: list[dict[str, Any]]) -> int:
        """Merge *new_lessons* into persistent storage; return count added."""
        existing = self._storage.load_lessons()
        existing_texts = {lesson.get("text", "") for lesson in existing}
        added = [lesson for lesson in new_lessons if lesson.get("text", "") not in existing_texts]
        if added:
            self._storage.save_lessons(existing + added)
        return len(added)

    def import_facts(self, new_facts: list[dict[str, Any]]) -> int:
        """Merge *new_facts* into persistent storage; return count added."""
        existing = self._storage.load_facts()
        existing_keys = {f.get("key", "") for f in existing}
        added = [f for f in new_facts if f.get("key", "") not in existing_keys]
        if added:
            self._storage.save_facts(existing + added)
        return len(added)

    # ------------------------------------------------------------------
    # 7. DNA tracking
    # ------------------------------------------------------------------

    def update_dna(self, component: str, version: str) -> None:
        """Record the version of a local component in the identity DNA."""
        self._identity.dna[component] = {"version": version, "updated": time.time()}
        identity_file = Path(self._config.data_dir) / "identity.json"  # type: ignore[arg-type]
        self._identity.save(identity_file)

    def get_dna_snapshot(self) -> dict[str, Any]:
        return dict(self._identity.dna)

    # ------------------------------------------------------------------
    # 8. Mutation / discovery
    # ------------------------------------------------------------------

    def discover_instances(self, scan_paths: list[Path]) -> list[dict[str, Any]]:
        """Scan *scan_paths* for other bridge instances (signature-file based).

        Signature files are defined in the local identity.  Only directories
        containing ALL signature files are considered bridge instances.
        """
        found = []
        sigs = set(self._identity.signature_files)
        for base in scan_paths:
            if not base.exists():
                continue
            for candidate in base.rglob("module.json"):
                parent = candidate.parent
                if all((parent / sig).exists() for sig in sigs):
                    found.append({
                        "path": str(parent),
                        "module_json": json.loads(candidate.read_text(encoding="utf-8")),
                    })
        return found

    def _hash_file(self, path: Path) -> str:
        h = hashlib.sha256()
        h.update(path.read_bytes())
        return h.hexdigest()[:12]
