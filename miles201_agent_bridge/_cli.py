"""Command line interface for 201miles-agent-bridge."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, is_dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from . import __version__
from .communication import CommunicationExecutor
from .config import BridgeConfig
from .config_adapter import PartnerConfigManager
from .delegation import ComplexityScorer
from .models import PartnerInfo, PartnerStatus, TokenZone
from .registry import PartnerRegistry


def _json_default(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value):
        return asdict(value)
    return str(value)


def _emit(payload: Any) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default))


def _config(args: argparse.Namespace) -> BridgeConfig:
    if args.data_dir:
        return BridgeConfig(data_dir=Path(args.data_dir))
    return BridgeConfig()


def _cmd_status(args: argparse.Namespace) -> int:
    cfg = _config(args)
    registry = PartnerRegistry(cfg)
    _emit(
        {
            "name": "201miles-agent-bridge",
            "version": __version__,
            "data_dir": cfg.data_dir,
            "db_path": cfg.db_path,
            "partners": registry.list_all(),
        }
    )
    return 0


def _cmd_delegate(args: argparse.Namespace) -> int:
    scorer = ComplexityScorer()
    text = " ".join(args.text)
    zone = TokenZone(args.zone)
    result = scorer.delegate(text, zone=zone)

    registry = PartnerRegistry(_config(args))
    registered = registry.list_all()
    if registered:
        active = registry.list_active(zone=zone)
        active_names = {partner.name for partner in active}
        if result.recommended_partner not in active_names:
            if active:
                result.recommended_partner = active[0].name
                result.reasoning["registry_override"] = "highest-priority-active"
            else:
                result.recommended_partner = "human"
                result.reasoning["registry_override"] = "no-active-partner"
            result.reasoning["partner"] = result.recommended_partner
    _emit(result)
    return 0


def _cmd_health(args: argparse.Namespace) -> int:
    executor = CommunicationExecutor(_config(args))
    if args.partner:
        _emit({args.partner: executor.health_check(args.partner)})
    else:
        _emit(executor.health_check_all())
    return 0


def _cmd_partners_list(args: argparse.Namespace) -> int:
    registry = PartnerRegistry(_config(args))
    _emit(registry.list_all())
    return 0


def _cmd_partners_add(args: argparse.Namespace) -> int:
    registry = PartnerRegistry(_config(args))
    partner = PartnerInfo(
        id=0,
        name=args.name,
        partner_type=args.type,
        api_endpoint=args.endpoint,
        capabilities=args.capabilities,
        cost_tier=args.cost_tier,
        token_zone=args.token_zone,
        priority=args.priority,
        status=args.status,
        success_rate=0.0,
    )
    existing = registry.get(args.name)
    if existing:
        partner.id = existing.id
        changed = registry.update(partner)
        _emit({"name": args.name, "updated": changed})
    else:
        partner_id = registry.add(partner)
        _emit({"name": args.name, "id": partner_id, "created": True})
    return 0


def _cmd_partners_remove(args: argparse.Namespace) -> int:
    registry = PartnerRegistry(_config(args))
    _emit({"name": args.name, "removed": registry.remove(args.name)})
    return 0


def _cmd_config_status(args: argparse.Namespace) -> int:
    manager = PartnerConfigManager(_config(args))
    _emit(manager.status_report())
    return 0


def _cmd_config_register(args: argparse.Namespace) -> int:
    manager = PartnerConfigManager(_config(args))
    if args.preview:
        _emit(manager.preview_registration(args.partner, capabilities=args.capabilities))
        return 0
    result = manager.apply_registration(
        args.partner,
        capabilities=args.capabilities,
        create_backup=not args.no_backup,
    )
    _emit(result)
    return 0 if result.supported else 2


def _cmd_config_deregister(args: argparse.Namespace) -> int:
    manager = PartnerConfigManager(_config(args))
    if args.preview:
        _emit(manager.preview_deregistration(args.partner))
        return 0
    result = manager.apply_deregistration(
        args.partner,
        create_backup=not args.no_backup,
    )
    _emit(result)
    return 0 if result.supported else 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="201miles-bridge")
    parser.add_argument("--data-dir", help="Override runtime data directory")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="Show runtime path and partner registry")
    p_status.set_defaults(func=_cmd_status)

    p_delegate = sub.add_parser("delegate", help="Score a task and recommend model/partner")
    p_delegate.add_argument("text", nargs="+", help="Task text")
    p_delegate.add_argument("--zone", type=int, choices=[1, 2, 3, 4], default=1)
    p_delegate.set_defaults(func=_cmd_delegate)

    p_health = sub.add_parser("health", help="Run partner health checks")
    p_health.add_argument("partner", nargs="?", help="Optional partner name")
    p_health.set_defaults(func=_cmd_health)

    p_partners = sub.add_parser("partners", help="Manage local partner registry")
    partners_sub = p_partners.add_subparsers(dest="partners_command", required=True)

    p_list = partners_sub.add_parser("list", help="List registered partners")
    p_list.set_defaults(func=_cmd_partners_list)

    p_add = partners_sub.add_parser("add", help="Add or update a partner")
    p_add.add_argument("name")
    p_add.add_argument("--type", default="ai_agent")
    p_add.add_argument("--endpoint", default="")
    p_add.add_argument("--capabilities", default="")
    p_add.add_argument("--cost-tier", choices=["free", "low", "medium", "high"], default="medium")
    p_add.add_argument("--token-zone", type=int, choices=[1, 2, 3, 4], default=1)
    p_add.add_argument("--priority", type=int, default=50)
    p_add.add_argument(
        "--status",
        choices=[s.value for s in PartnerStatus],
        default=PartnerStatus.UNKNOWN.value,
    )
    p_add.set_defaults(func=_cmd_partners_add)

    p_remove = partners_sub.add_parser("remove", help="Remove a partner")
    p_remove.add_argument("name")
    p_remove.set_defaults(func=_cmd_partners_remove)

    p_config = sub.add_parser("config", help="Manage partner runtime config wiring")
    config_sub = p_config.add_subparsers(dest="config_command", required=True)

    p_config_status = config_sub.add_parser(
        "status", help="Show detected partner config wiring"
    )
    p_config_status.set_defaults(func=_cmd_config_status)

    p_config_register = config_sub.add_parser(
        "register", help="Append bridge wiring to a partner config"
    )
    p_config_register.add_argument("partner")
    p_config_register.add_argument(
        "--capabilities", default="routing,health-check"
    )
    p_config_register.add_argument(
        "--preview", action="store_true", help="Show the planned edit without writing"
    )
    p_config_register.add_argument(
        "--no-backup", action="store_true", help="Skip backup before writing"
    )
    p_config_register.set_defaults(func=_cmd_config_register)

    p_config_deregister = config_sub.add_parser(
        "deregister", help="Remove bridge wiring from a partner config"
    )
    p_config_deregister.add_argument("partner")
    p_config_deregister.add_argument(
        "--preview", action="store_true", help="Show the planned edit without writing"
    )
    p_config_deregister.add_argument(
        "--no-backup", action="store_true", help="Skip backup before writing"
    )
    p_config_deregister.set_defaults(func=_cmd_config_deregister)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
