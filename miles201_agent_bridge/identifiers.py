"""Validation and collision-resistant filenames for partner operations."""

from __future__ import annotations

import re
import time
import uuid


_PARTNER_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def validate_partner_name(partner_name: str) -> str:
    """Return a safe partner identifier or raise ``ValueError``.

    Partner names are embedded in filenames and glob patterns. Restricting the
    alphabet prevents path traversal and wildcard expansion at those sinks.
    """
    if not isinstance(partner_name, str) or not _PARTNER_NAME.fullmatch(partner_name):
        raise ValueError(
            "partner name must match [A-Za-z0-9][A-Za-z0-9._-]{0,127}"
        )
    return partner_name


def new_partner_filename(partner_name: str, suffix: str = ".json") -> str:
    """Build a sortable, collision-resistant filename for one partner event."""
    partner_name = validate_partner_name(partner_name)
    return f"{partner_name}_{time.time_ns()}_{uuid.uuid4().hex}{suffix}"
