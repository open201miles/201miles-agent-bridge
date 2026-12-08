"""
201miles-agent-bridge
====================
Standalone partner-runtime layer extracted from BACH.
Provides: PartnerRegistry, CommunicationExecutor, InteractionProtocol,
           PartnerConfigManager, ComplexityScorer.

All components are userneutral — no hardcoded paths, no bach.db dependency.
Paths are injected via BridgeConfig (default: ~/.201miles-agent-bridge/).

Quick start::

    from miles201_agent_bridge import BridgeConfig, PartnerRegistry, ComplexityScorer

    cfg = BridgeConfig()
    registry = PartnerRegistry(cfg)
    scorer = ComplexityScorer()
    result = scorer.delegate("Implement a REST API with JWT auth")
    print(result.recommended_model, result.recommended_partner)
"""

from .config import BridgeConfig
from ._version import __version__
from .models import (
    DelegationResult,
    DetectionResult,
    PartnerInfo,
    PartnerStatus,
    RouteResult,
    TokenZone,
)
from .registry import PartnerRegistry
from .communication import CommunicationExecutor
from .protocol import InteractionProtocol, JsonFileBackend, StorageBackend
from .config_adapter import ConfigEditPlan, PartnerConfigManager
from .delegation import ComplexityScorer

__all__ = [
    "__version__",
    "BridgeConfig",
    "PartnerInfo",
    "PartnerStatus",
    "TokenZone",
    "DetectionResult",
    "RouteResult",
    "DelegationResult",
    "PartnerRegistry",
    "CommunicationExecutor",
    "InteractionProtocol",
    "StorageBackend",
    "JsonFileBackend",
    "ConfigEditPlan",
    "PartnerConfigManager",
    "ComplexityScorer",
]
