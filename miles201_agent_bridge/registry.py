"""
201miles-agent-bridge — PartnerRegistry
=======================================
Owns its own SQLite database (bridge.db).
No connection to bach.db or any external schema.

Provides CRUD + zone-aware query operations for registered partners.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional

from .config import BridgeConfig
from .models import PartnerInfo, PartnerStatus, TokenZone


_SCHEMA = """
CREATE TABLE IF NOT EXISTS partners (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL UNIQUE,
    partner_type  TEXT    NOT NULL DEFAULT 'unknown',
    api_endpoint  TEXT    NOT NULL DEFAULT '',
    capabilities  TEXT    NOT NULL DEFAULT '',
    cost_tier     TEXT    NOT NULL DEFAULT 'medium',
    token_zone    INTEGER NOT NULL DEFAULT 1,
    priority      INTEGER NOT NULL DEFAULT 50,
    status        TEXT    NOT NULL DEFAULT 'unknown',
    success_rate  REAL    NOT NULL DEFAULT 0.0
);
"""


class PartnerRegistry:
    """Persistent store for agent/service partner registrations.

    Example::

        cfg = BridgeConfig()
        registry = PartnerRegistry(cfg)
        registry.add(PartnerInfo(id=0, name="gemini", partner_type="ai_agent",
                                  api_endpoint="", capabilities="research,summarise"))
        active = registry.list_active(zone=TokenZone.ZONE_2)
    """

    def __init__(self, config: BridgeConfig) -> None:
        self._config = config
        self._db_path: Path = config.db_path  # type: ignore[assignment]
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._bootstrap()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _bootstrap(self) -> None:
        with self._connect() as con:
            con.executescript(_SCHEMA)

    @contextmanager
    def _connect(self) -> Generator[sqlite3.Connection, None, None]:
        con = sqlite3.connect(str(self._db_path))
        con.row_factory = sqlite3.Row
        try:
            yield con
            con.commit()
        finally:
            con.close()

    @staticmethod
    def _row_to_info(row: sqlite3.Row) -> PartnerInfo:
        return PartnerInfo(
            id=row["id"],
            name=row["name"],
            partner_type=row["partner_type"],
            api_endpoint=row["api_endpoint"],
            capabilities=row["capabilities"],
            cost_tier=row["cost_tier"],
            token_zone=row["token_zone"],
            priority=row["priority"],
            status=row["status"],
            success_rate=row["success_rate"],
        )

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def add(self, partner: PartnerInfo) -> int:
        """Insert a new partner; return its assigned id."""
        with self._connect() as con:
            cur = con.execute(
                """INSERT INTO partners
                   (name, partner_type, api_endpoint, capabilities,
                    cost_tier, token_zone, priority, status, success_rate)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (
                    partner.name,
                    partner.partner_type,
                    partner.api_endpoint,
                    partner.capabilities,
                    partner.cost_tier,
                    partner.token_zone,
                    partner.priority,
                    partner.status,
                    partner.success_rate,
                ),
            )
            return cur.lastrowid  # type: ignore[return-value]

    def update(self, partner: PartnerInfo) -> bool:
        """Update an existing partner by name; return True if a row was changed."""
        with self._connect() as con:
            cur = con.execute(
                """UPDATE partners SET
                   partner_type=?, api_endpoint=?, capabilities=?,
                   cost_tier=?, token_zone=?, priority=?, status=?, success_rate=?
                   WHERE name=?""",
                (
                    partner.partner_type,
                    partner.api_endpoint,
                    partner.capabilities,
                    partner.cost_tier,
                    partner.token_zone,
                    partner.priority,
                    partner.status,
                    partner.success_rate,
                    partner.name,
                ),
            )
            return cur.rowcount > 0

    def remove(self, name: str) -> bool:
        """Delete a partner by name; return True if it existed."""
        with self._connect() as con:
            cur = con.execute("DELETE FROM partners WHERE name=?", (name,))
            return cur.rowcount > 0

    def get(self, name: str) -> Optional[PartnerInfo]:
        """Retrieve a single partner by name, or None."""
        with self._connect() as con:
            row = con.execute(
                "SELECT * FROM partners WHERE name=?", (name,)
            ).fetchone()
            return self._row_to_info(row) if row else None

    def list_all(self) -> list[PartnerInfo]:
        """Return all registered partners sorted by priority descending."""
        with self._connect() as con:
            rows = con.execute(
                "SELECT * FROM partners ORDER BY priority DESC"
            ).fetchall()
            return [self._row_to_info(r) for r in rows]

    # ------------------------------------------------------------------
    # Zone-aware queries (Zone policy from models.TokenZone)
    # ------------------------------------------------------------------

    def list_active(self, zone: TokenZone = TokenZone.ZONE_1) -> list[PartnerInfo]:
        """Return online partners allowed in *zone*.

        Zone rules:
          Zone 1 — online partners with token_zone <= 1
          Zone 2 — token_zone <= 2 AND cost_tier in ('free','low')
          Zone 3 — token_zone <= 3 AND partner_type = 'local'
          Zone 4 — human only (returns empty list; caller must escalate)
        """
        if zone == TokenZone.ZONE_4:
            return []

        with self._connect() as con:
            if zone == TokenZone.ZONE_1:
                sql = (
                    "SELECT * FROM partners WHERE status=? AND token_zone<=? "
                    "ORDER BY priority DESC"
                )
                params: tuple = (PartnerStatus.ONLINE.value, zone.value)
            elif zone == TokenZone.ZONE_2:
                sql = (
                    "SELECT * FROM partners WHERE status=? "
                    "AND token_zone<=? "
                    "AND cost_tier IN ('free','low') "
                    "ORDER BY priority DESC"
                )
                params = (PartnerStatus.ONLINE.value, zone.value)
            else:  # ZONE_3
                sql = (
                    "SELECT * FROM partners WHERE status=? "
                    "AND token_zone<=? "
                    "AND partner_type='local' "
                    "ORDER BY priority DESC"
                )
                params = (PartnerStatus.ONLINE.value, zone.value)

            rows = con.execute(sql, params).fetchall()
            return [self._row_to_info(r) for r in rows]

    def update_status(self, name: str, status: PartnerStatus) -> bool:
        """Update only the status field of a partner."""
        with self._connect() as con:
            cur = con.execute(
                "UPDATE partners SET status=? WHERE name=?",
                (status.value, name),
            )
            return cur.rowcount > 0

    def record_outcome(self, name: str, success: bool) -> None:
        """Update rolling success_rate with a new outcome (exponential moving avg)."""
        partner = self.get(name)
        if partner is None:
            return
        alpha = 0.1
        new_rate = alpha * (1.0 if success else 0.0) + (1 - alpha) * partner.success_rate
        with self._connect() as con:
            con.execute(
                "UPDATE partners SET success_rate=? WHERE name=?",
                (round(new_rate, 4), name),
            )
