"""
201miles-agent-bridge — CommunicationExecutor
=============================================
Pattern-based auto-routing to partner agents.
All paths are injected via BridgeConfig; no BACH_ROOT references.

Ported from BACH tools/partner_communication/communication.py v1.1.0.
BACH coupling removed: BACH_ROOT, DATA_DIR, DB_PATH, LOGS_DIR, MESSAGES_DIR.
"""

from __future__ import annotations

import json
import re
import urllib.request
import urllib.error
from pathlib import Path
from typing import Any, Optional

from .config import BridgeConfig
from .identifiers import new_partner_filename
from .models import DetectionResult, PartnerStatus, RouteResult


# ---------------------------------------------------------------------------
# Recognition patterns (keyword + regex + priority per partner)
# ---------------------------------------------------------------------------

RECOGNITION_PATTERNS: dict[str, dict[str, Any]] = {
    "user": {
        "keywords": ["help", "explain", "what is", "wie", "erkläre", "question", "frage"],
        "patterns": [r"\?$", r"^(was|wie|warum|wann|wer)\b"],
        "priority": 10,
    },
    "ollama": {
        "keywords": ["local", "lokal", "offline", "privat", "llm", "generate", "complete"],
        "patterns": [r"\b(ollama|llama|mistral|qwen)\b"],
        "priority": 80,
    },
    "pubmed": {
        "keywords": ["medical", "clinical", "drug", "diagnosis", "medizin", "study", "trial"],
        "patterns": [r"\b(pubmed|ncbi|doi)\b", r"\b(pmid|pmcid)\b"],
        "priority": 70,
    },
    "google_drive": {
        "keywords": ["document", "spreadsheet", "drive", "gdoc", "gsheet"],
        "patterns": [r"docs\.google\.com", r"drive\.google\.com"],
        "priority": 60,
    },
    "gemini": {
        "keywords": ["gemini", "google ai", "search", "web", "research", "recherche"],
        "patterns": [r"\b(gemini|bard|google)\b"],
        "priority": 75,
    },
    "gpt": {
        "keywords": ["openai", "chatgpt", "gpt", "codex"],
        "patterns": [r"\b(gpt-?\d|chatgpt|openai|codex)\b"],
        "priority": 70,
    },
}

# ---------------------------------------------------------------------------
# Health-check configuration per partner
# ---------------------------------------------------------------------------

HEALTH_CHECKS: dict[str, dict[str, Any]] = {
    "ollama": {
        "method": "http",
        "url": "http://localhost:11434/api/tags",
        "timeout": 3,
    },
    "pubmed": {
        "method": "http",
        "url": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/einfo.fcgi?retmode=json",
        "timeout": 5,
    },
    "gemini": {
        "method": "api",
        "check": "gemini_available",
        "timeout": 5,
    },
    "gpt": {
        "method": "api",
        "check": "gpt_available",
        "timeout": 5,
    },
    "google_drive": {
        "method": "api",
        "check": "gdrive_available",
        "timeout": 5,
    },
}


class CommunicationExecutor:
    """Route messages to the appropriate partner based on content patterns.

    Example::

        cfg = BridgeConfig()
        executor = CommunicationExecutor(cfg)
        status = executor.health_check("ollama")
        result = executor.route("Erkläre mir, was ein LLM ist")
    """

    def __init__(self, config: BridgeConfig) -> None:
        self._config = config
        config.ensure_dirs()

    # ------------------------------------------------------------------
    # Pattern detection
    # ------------------------------------------------------------------

    def detect_partners(self, text: str) -> list[DetectionResult]:
        """Score all partners against *text* and return sorted detections."""
        results: list[DetectionResult] = []
        text_lower = text.lower()

        for partner_name, rules in RECOGNITION_PATTERNS.items():
            keywords_hit = [kw for kw in rules["keywords"] if kw in text_lower]
            patterns_hit = [
                p for p in rules["patterns"] if re.search(p, text, re.IGNORECASE)
            ]
            if keywords_hit or patterns_hit:
                confidence = min(
                    1.0,
                    len(keywords_hit) * 0.15 + len(patterns_hit) * 0.3,
                )
                results.append(
                    DetectionResult(
                        partner_name=partner_name,
                        confidence=round(confidence, 2),
                        matched_keywords=keywords_hit,
                        matched_patterns=patterns_hit,
                        priority=rules["priority"],
                    )
                )

        results.sort(key=lambda r: (r.priority, r.confidence), reverse=True)
        return results

    # ------------------------------------------------------------------
    # Health checks
    # ------------------------------------------------------------------

    def health_check(self, partner_name: str) -> PartnerStatus:
        """Probe a partner's availability; return PartnerStatus."""
        cfg = HEALTH_CHECKS.get(partner_name)
        if cfg is None:
            return PartnerStatus.UNKNOWN

        method = cfg["method"]
        timeout = cfg.get("timeout", 5)

        try:
            if method == "http":
                req = urllib.request.urlopen(cfg["url"], timeout=timeout)
                return PartnerStatus.ONLINE if req.status < 400 else PartnerStatus.DEGRADED
            elif method == "mcp":
                # MCP check: just try to reach the host port
                import socket
                host, port = cfg.get("host", "localhost"), cfg.get("port", 8080)
                with socket.create_connection((host, port), timeout=timeout):
                    pass
                return PartnerStatus.ONLINE
            else:
                # "api" checks are environment-dependent; return UNKNOWN by default
                return PartnerStatus.UNKNOWN
        except Exception:
            return PartnerStatus.OFFLINE

    def health_check_all(self) -> dict[str, PartnerStatus]:
        """Probe all known partners and return a status map."""
        return {name: self.health_check(name) for name in HEALTH_CHECKS}

    # ------------------------------------------------------------------
    # Routing
    # ------------------------------------------------------------------

    def route(
        self,
        message: str,
        preferred_partner: Optional[str] = None,
    ) -> RouteResult:
        """Detect the best partner for *message* and dispatch to it.

        If *preferred_partner* is given, it bypasses detection and routes directly.
        """
        if preferred_partner:
            return self._dispatch(preferred_partner, message)

        detections = self.detect_partners(message)
        if not detections:
            return RouteResult(routed_to="user", method="user", success=True,
                               response="No partner detected; returning to user.")

        top = detections[0]
        return self._dispatch(top.partner_name, message)

    def _dispatch(self, partner_name: str, message: str) -> RouteResult:
        """Call the right routing method for each partner type."""
        if partner_name == "user":
            return self._route_to_user(message)
        if partner_name == "ollama":
            return self._route_to_ollama(message)
        if partner_name in ("gemini", "gpt"):
            return self._route_to_external_ai(partner_name, message)
        # Generic: write to outbox for async pickup
        return self._route_to_outbox(partner_name, message)

    def _route_to_user(self, message: str) -> RouteResult:
        return RouteResult(routed_to="user", method="user", success=True,
                           response=f"[user] {message}")

    def _route_to_ollama(self, message: str) -> RouteResult:
        endpoint = "http://localhost:11434/api/generate"
        try:
            payload = json.dumps({"model": "qwen3:4b", "prompt": message, "stream": False})
            req = urllib.request.Request(
                endpoint,
                data=payload.encode(),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read())
                return RouteResult(routed_to="ollama", method="http", success=True,
                                   response=data.get("response", ""))
        except Exception as exc:
            return RouteResult(routed_to="ollama", method="http", success=False,
                               error=str(exc))

    def _route_to_external_ai(self, partner_name: str, message: str) -> RouteResult:
        # External AI partners (gemini, gpt) are reached via their own CLIs /
        # companion scripts. We write a request file to the outbox and note the method.
        return self._route_to_outbox(partner_name, message, method="api")

    def _route_to_outbox(
        self, partner_name: str, message: str, method: str = "outbox"
    ) -> RouteResult:
        """Write message to outbox for asynchronous partner pickup."""
        outbox_dir = Path(self._config.outbox_dir)  # type: ignore[arg-type]
        outbox_dir.mkdir(parents=True, exist_ok=True)

        import time
        ts = int(time.time())
        out_file = outbox_dir / new_partner_filename(partner_name)
        payload = {"partner": partner_name, "message": message, "ts": ts}
        out_file.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

        return RouteResult(
            routed_to=partner_name,
            method=method,
            success=True,
            response=f"Message queued in outbox: {out_file.name}",
        )
