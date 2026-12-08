<img src="assets/banner.png" width="100%" alt="201miles Agent Bridge banner">

# 201miles Agent Bridge

[![CI](https://github.com/open201miles/201miles-agent-bridge/actions/workflows/ci.yml/badge.svg)](https://github.com/open201miles/201miles-agent-bridge/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-%3E%3D3.10-blue.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/dependencies-zero%20(stdlib%20only)-brightgreen.svg)](pyproject.toml)
[![Tests: 67 passed](https://img.shields.io/badge/tests-67%20passed%20%7C%20100%25%20green-brightgreen.svg)](tests/)
[![Architecture: Multi-Agent Bridge](https://img.shields.io/badge/architecture-multi--agent%20bridge-informational.svg)](README.md)
[![Privacy: Local-First](https://img.shields.io/badge/Privacy-Local--First%20%7C%20Zero--Egress-success.svg)](THIRD_PARTY_LICENSES.md)
[![Ecosystem: open201miles](https://img.shields.io/badge/open201miles-Ecosystem-blue.svg)](https://github.com/open201miles)
[![Umbrella: open201miles](https://img.shields.io/badge/ecosystem-open201miles-purple.svg)](https://github.com/open201miles)
[![Status: Staging Candidate](https://img.shields.io/badge/status-staging%20%7C%20candidate-orange.svg)](RELEASE_GATE.md)
[![Code Style: Ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Security: Audited](https://img.shields.io/badge/security-audited%20%7C%2048h%20SLA-blue.svg)](SECURITY.md)
[![Attribution: NOTICE](https://img.shields.io/badge/attribution-NOTICE-informational.svg)](NOTICE)

Standalone, zero-dependency partner-runtime layer — extracted from BACH, userneutral.

Coordinates diverse partner agents (Gemini, Claude, GPT, Ollama, Human) without BACH dependency. Works in any Python ≥ 3.10 project, relying exclusively on the Python standard library.

**Status:** Public release. The runtime is fully functional and tested, and its canonical source is the private repository `open201miles/201miles-agent-bridge`; published in `open201miles`. See [`RELEASE_GATE.md`](RELEASE_GATE.md) for the authoritative readiness state.

**🇩🇪 Deutsche Version:** [README_de.md](README_de.md) | **🤖 LLM Index:** [`llms.txt`](llms.txt)

---

## Quick Navigation

- [Architecture & Component Model](#architecture--component-model)
- [Delegation & Routing Lifecycle](#delegation--routing-lifecycle)
- [Configuration & Rollback Lifecycle](#configuration--rollback-lifecycle)
- [Components & Responsibilities](#components--responsibilities)
- [Installation](#installation)
- [Quickstart](#quickstart)
- [CLI Reference](#cli-reference)
- [Workspace Structure](#workspace-structure)
- [Token Zones & Privacy Model](#token-zones--privacy-model)
- [Target Personas & Discoverability](#target-personas--discoverability)
- [Comparative Matrix vs. Alternatives](#comparative-matrix-vs-alternatives)
- [Provenance & Decoupling](#provenance--decoupling)
- [Optional Adapters](#optional-adapters)
- [Third-Party Licenses & Compliance](#third-party-licenses--compliance)
- [Tests & Verification](#tests--verification)

---

## Architecture & Component Model

The bridge provides an unopinionated, decoupled coordination layer. All path configurations are explicitly injected via `BridgeConfig`, ensuring zero leakage of hardcoded host paths.

```mermaid
graph TD
    User["User / Client Application"]
    CLI["CLI Tool (201miles-bridge)"]

    subgraph BridgeCore["201miles-agent-bridge Core (stdlib only)"]
        Config["BridgeConfig<br/>(Path injection & env override)"]
        Scorer["ComplexityScorer<br/>(Score 0-100 & Model Selection)"]
        Registry["PartnerRegistry<br/>(SQLite CRUD & TokenZone Queries)"]
        Executor["CommunicationExecutor<br/>(Pattern Routing & Health Checks)"]
        Protocol["InteractionProtocol<br/>(Handshake, DNA Tracking & Storage)"]
        ConfigMgr["PartnerConfigManager<br/>(Safe Preview & Config Updates)"]
    end

    subgraph StorageWorkspaces["Storage & Workspaces"]
        DB[("SQLite DB (bridge.db)")]
        DiskStorage["JsonFileBackend<br/>(lessons.json, facts.json, identity.json)"]
        PartnerWS["Partner Workspaces<br/>(partners/partner/inbox, outbox, workspace)"]
        Backups["Config Backups<br/>(backups/partner-config/)"]
    end

    subgraph Partners["Coordinated Partner Ecosystem"]
        Claude["Claude (Anthropic)<br/>(Cloud / High Complexity)"]
        Gemini["Gemini (Google)<br/>(Cloud / High Rigor)"]
        GPT["GPT / Codex (OpenAI)<br/>(Cloud / Architecture)"]
        Ollama["Ollama (Local)<br/>(Zero-Egress / Zone 3)"]
        Human["Human Operator<br/>(Zone 4 Fallback)"]
    end

    User -->|"Python API calls"| Scorer
    CLI -->|"Command invocation"| Scorer
    User -->|"Direct execution"| Executor
    CLI -->|"Config management"| ConfigMgr

    Config -.->|"Injects paths"| Registry
    Config -.->|"Injects paths"| Executor
    Config -.->|"Injects paths"| Protocol
    Config -.->|"Injects paths"| ConfigMgr

    Scorer -->|"Filters eligible partners"| Registry
    Executor -->|"Dispatches requests"| Protocol
    Registry -->|"Persists state"| DB
    Protocol -->|"Atomic JSON writes"| DiskStorage
    Protocol -->|"Message exchange"| PartnerWS
    ConfigMgr -->|"Creates safe rollback backups"| Backups

    Executor -->|"Pattern-routed delivery"| Claude
    Executor -->|"Pattern-routed delivery"| Gemini
    Executor -->|"Pattern-routed delivery"| GPT
    Executor -->|"HTTP health & local routing"| Ollama
    Executor -->|"Outbox escalation"| Human
```

---

## Delegation & Routing Lifecycle

The sequence below illustrates how an incoming task is scored for complexity, matched against eligible online partners in the active token zone, and queued safely via atomic outbox protocols.

```mermaid
sequenceDiagram
    autonumber
    participant App as "Client / CLI"
    participant Scorer as "ComplexityScorer"
    participant Reg as "PartnerRegistry"
    participant Exec as "CommunicationExecutor"
    participant Proto as "InteractionProtocol"
    participant Partner as "Partner Agent (e.g. Ollama/Claude)"

    App->>Scorer: delegate(task, zone=TokenZone.ZONE_1)
    Note over Scorer: Calculate complexity score (0-100) - Select model tier
    Scorer->>Reg: list_active(zone=TokenZone.ZONE_1)
    Reg-->>Scorer: Return active online partners
    Note over Scorer: Filter recommendation by available partner capabilities
    Scorer-->>App: DelegationResult(model, partner, score, breakdown)

    App->>Exec: route(message, partner="ollama")
    Exec->>Proto: send_request(partner="ollama", request_data)
    Note over Proto: Validate partner name - Prevent directory traversal
    Proto->>Partner: Deliver request packet to partner outbox/endpoint
    Partner-->>Proto: Return handshake / result acknowledgment
    Proto-->>Exec: RouteResult(success=true, routed_to="ollama")
    Exec-->>App: Completed execution response
```

---

## Configuration & Rollback Lifecycle

The sequence below illustrates the non-destructive configuration protocol implemented by `PartnerConfigManager`. It allows operators to dry-run changes using `--preview`, automatically captures timestamped rollback snapshots before writes, and injects managed bridge blocks safely into host agent configurations (e.g. `~/CLAUDE.md`).

```mermaid
sequenceDiagram
    autonumber
    participant Op as "Operator / CLI (201miles-bridge)"
    participant Mgr as "PartnerConfigManager"
    participant Backup as "Backup Storage (<data-dir>/backups/)"
    participant Target as "Agent Config File (e.g. ~/CLAUDE.md)"

    Op->>Mgr: "config register claude --preview"
    Note over Mgr: Detect agent file & synthesize bridge marker block
    Mgr-->>Op: "PreviewResult(diff_preview, no_write=True)"

    Op->>Mgr: "config register claude"
    Note over Mgr: Verify existing config integrity
    Mgr->>Backup: "Create timestamped rollback snapshot"
    Backup-->>Mgr: "Backup verified"
    Mgr->>Target: "Atomically inject bridge marker block"
    Target-->>Mgr: "Write acknowledged"
    Mgr-->>Op: "ConfigResult(success=True, backup_path)"
```

---

## Components & Responsibilities

| Module | Primary Class | Responsibility |
|---|---|---|
| `config.py` | `BridgeConfig` | Injectable path container (Default `~/.201miles-agent-bridge/`, override via `MILES201_BRIDGE_DATA_DIR`) |
| `models.py` | Data Models & Enums | Shared dataclasses: `PartnerInfo`, `PartnerStatus`, `TokenZone`, `DelegationResult`, `RouteResult` |
| `registry.py` | `PartnerRegistry` | SQLite CRUD (`bridge.db`) for partner registrations, rolling success-rate tracking, zone-aware queries |
| `communication.py` | `CommunicationExecutor` | Pattern-based message routing, HTTP/MCP health checks, safe outbox fallback delivery |
| `protocol.py` | `InteractionProtocol` | Handshake, payload transfer, DNA tracking, and `StorageBackend` (`JsonFileBackend` default) |
| `config_adapter.py` | `PartnerConfigManager` | Detects installed LLM agents (Claude, Gemini, Ollama), writes bridge config with preview and backups |
| `delegation.py` | `ComplexityScorer` | Heuristic complexity score (0–100), model tier recommendation (haiku/sonnet/opus), partner matching |
| `_cli.py` | `main` | Standalone CLI `201miles-bridge` providing command-line access to all bridge capabilities |

Partner identifiers used in protocol and outbox filenames are strictly restricted to a safe alphanumeric alphabet (`[a-z0-9_-]`). Event filenames include a nanosecond timestamp and a random nonce to prevent overwrite collisions.

---

## Installation

```bash
# Install locally in editable mode
pip install -e .

# Or import directly into any Python >= 3.10 project (zero external dependencies!)
```

---

## Quickstart

```python
from miles201_agent_bridge import BridgeConfig, PartnerRegistry, ComplexityScorer, TokenZone

# 1. Initialize configuration with injected storage directory
cfg = BridgeConfig()      # or: BridgeConfig(data_dir=Path("/custom/path"))

# 2. Query or manage partners
registry = PartnerRegistry(cfg)

# 3. Score task complexity and delegate
scorer = ComplexityScorer()
result = scorer.delegate("Implement REST API with JWT auth and rate limiting", zone=TokenZone.ZONE_1)

print(f"Recommended Model:   {result.recommended_model}")    # "opus"
print(f"Recommended Partner: {result.recommended_partner}")  # "gpt"
print(f"Complexity Score:    {result.complexity_score}")      # e.g. 65
```

---

## CLI Reference

The package exposes the standalone executable `201miles-bridge`:

```bash
# Inspect status and data storage
201miles-bridge status

# Delegate a task with token zone filtering
201miles-bridge delegate "Implement a REST API with JWT auth" --zone 1

# Manage partner agents
201miles-bridge partners list
201miles-bridge partners add gemini --cost-tier free --status online

# Check partner health
201miles-bridge health ollama

# Safe partner configuration management
201miles-bridge config status
201miles-bridge config register claude --preview
201miles-bridge config register claude
201miles-bridge config deregister claude --preview
```

All commands accept `--data-dir <path>` before the subcommand. Without it, data is stored under `~/.201miles-agent-bridge/`.

`config register` and `config deregister` are explicit write operations for Claude/Gemini/Ollama runtime config files. Use `--preview` first to inspect the bridge-owned block without exposing existing config contents. Real writes automatically create a timestamped backup in `<data-dir>/backups/partner-config/`.

---

## Workspace Structure

```
partners/
├── claude/
│   ├── inbox/
│   ├── outbox/
│   ├── workspace/
│   └── partner_config.json
├── gemini/   (mirrors claude structure)
└── ollama/   (mirrors claude structure)
```

---

## Token Zones & Privacy Model

To prevent accidental data leakage, `201miles-agent-bridge` categorizes execution requests into four distinct privacy and governance tiers:

| Token Zone | Identifier | Privacy Level | Eligible Partners | Typical Use Case |
|---|---|---|---|---|
| **Zone 1** | `ZONE_1` | Public / Cloud | All online partners (Claude, Gemini, GPT, Ollama) | Public code, open documentation, non-sensitive queries |
| **Zone 2** | `ZONE_2` | Low-Cost / Free | Partners with `cost_tier` `free` or `low` | High-volume batch preprocessing, background summaries |
| **Zone 3** | `ZONE_3` | Local-Only | Local offline runtimes only (e.g., Ollama) | Proprietary code, confidential data, zero-egress policies |
| **Zone 4** | `ZONE_4` | Sensitive / Human | Human operator only (no AI dispatch) | Secrets handling, credentials, final approval sign-offs |

---

## Target Personas & Discoverability

### [PERSONA-01] Multi-Agent System Engineers & Swarm Architects
- **Goal:** Coordinate heterogeneous AI agent teams (Gemini, Claude, GPT, Ollama) without heavy graph engine overhead.
- **Why 201miles-agent-bridge:** Lightweight stdlib-only core, SQLite partner registry, and flexible outbox communication.

### [PERSONA-02] Privacy-Conscious & Air-Gapped Developers
- **Goal:** Execute AI agent workflows in air-gapped or confidential environments without cloud token leaks.
- **Why 201miles-agent-bridge:** Strict Token Zone 3 (Local Ollama only) and Zone 4 (Human-only), local SQLite storage, and zero telemetry.

### [PERSONA-03] Enterprise Automation & DevOps Compliance Officers
- **Goal:** Safely integrate AI tools into developer machines without destructive configuration overwrites.
- **Why 201miles-agent-bridge:** Non-destructive preview mode (`--preview`) and automatic rollback backups before any configuration edits.

### [PERSONA-04] Tool Builders & MCP Integrators
- **Goal:** Programmatically route tasks between fast/cheaper models and deep reasoning models.
- **Why 201miles-agent-bridge:** Pure Python `ComplexityScorer` (0–100) running in sub-millisecond time with zero API cost.

---

## Comparative Matrix vs. Alternatives

| Feature / Dimension | `201miles-agent-bridge` | Heavy Cloud Frameworks (LangChain / CrewAI) | Monolithic Tools (Raw BACH Codebase) | Ad-Hoc Process Scripts |
|---|---|---|---|---|
| **Runtime Dependencies** | **0 (Stdlib only)** | 50+ third-party packages | Highly coupled | 0 |
| **Local-First / Zero-Egress** | **Native (Zone 3 & 4)** | Complex configuration | Local-focused | Ad-hoc |
| **Privacy / Token Governance** | **4 Token Zones** | Typically Cloud-First | None | Manual |
| **Complexity Scoring** | **Built-in Heuristic (0-100)** | LLM-based (slow & costly) | Rigid | None |
| **State Persistence** | **SQLite + Atomic JSON** | Heavy Vector DBs | SQLite (bach.db coupled) | Loose text files |
| **Config Rollback & Previews** | **Native Preview + Backups** | None | None | None |
| **Dual Interface (CLI + API)** | **Full Parity** | Partial / Python-only | Script-based | Fragmented |
| **Cross-Platform Portability** | **Windows, macOS, Linux** | OS-dependent binary wheels | Linux/WSL bias | Shell-dependent |

---

## Provenance & Decoupling

Extracted from BACH (`github.com/open201miles/bach`), License MIT.
Removed BACH couplings:

- `from .base import BaseHandler` / `_canonical_db` (partner.py)
- `BACH_ROOT` path derivation + `DATA_DIR/DB_PATH/MESSAGES_DIR` (communication.py)
- Direct `BACH_DB` SQLite access in `_import_lessons/facts_from_db` (interaction_protocol.py)
- `from hub._services.delegation.strecken_analyse import …` (complexity_scorer.py)
- `# BACH Integration` markers + `[BACH_ROOT_PATH]` (partner_config_manager.py)
- Hardcoded `SIGNATURE_FILES = ["SKILL.md","bach.py"]` (now configurable)
- Hardcoded `_get_default_scan_paths` (host-specific local paths) (removed)

---

## Optional Adapters

- **clutch** (`StreckenAnalyse`): richer task profiling engine. Documented as adapter hook in `delegation.py`.
- **USMC**: alternative `StorageBackend` for persistent memory. Documented as adapter hook in `protocol.py`.

Both remain completely optional and are **not** imported by default.

---

## Third-Party Licenses & Compliance

`201miles-agent-bridge` enforces a strict zero-dependency runtime standard and is 100% permissive:
- **Runtime:** Zero external dependencies (Python Standard Library only).
- **License:** MIT License ([LICENSE](LICENSE)).
- **Audit Details:** Full SPDX compliance and audit report available in [`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md).

---

## Tests & Verification

```bash
# Run complete test suite (unit tests, CLI smoke tests, and metadata contract tests)
PYTHONIOENCODING=utf-8 python -m pytest tests/ -v
```
