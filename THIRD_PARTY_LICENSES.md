# Third-Party Licenses & Compliance Audit — 201miles-agent-bridge

> **Stand:** 2026-09-14
> **Status:** AUDITED — 100% Permissive & Zero Copyleft
> **Package:** `201miles-agent-bridge` (v1.0.2)
> **Repository:** `open201miles/201miles-agent-bridge`

---

## 1. Overview & Dependency Architecture

`201miles-agent-bridge` is designed with strict **zero external runtime dependencies**. The complete partner-runtime layer, configuration injection, complexity scoring, SQLite persistence, and outbox routing are built exclusively on top of the Python standard library.

| Layer | Direct External Dependencies | Total Count | License Types |
|---|---|---|---|
| **Runtime** (`dependencies`) | None (Python Standard Library only) | 0 | Python Software Foundation License (PSFL) |
| **Development & Testing** (`optional-dependencies.dev`) | `pytest`, `pytest-cov` | 2 | MIT |

---

## 2. Runtime Standard Library Usage

The runtime operates entirely within the Python Standard Library (Python ≥ 3.10):

| Stdlib Module | Primary Use Case in `201miles-agent-bridge` | Governance Guarantee |
|---|---|---|
| `sqlite3` | Local ACID persistence in `PartnerRegistry` (`bridge.db`) | Local-First, Zero-Egress |
| `pathlib` | Path normalization, boundary traversal protection | Sandboxed Workspaces |
| `dataclasses` / `enum` | Shared data models and token zone classification | Type Safety |
| `json` | Serializing lessons, facts, identity files atomically | Deterministic Formatting |
| `urllib.request` | Health probe checks against local/remote partner endpoints | Configurable Timeout |
| `argparse` | Standalone CLI entrypoint (`201miles-bridge`) | Zero-Dependency CLI |
| `shutil` / `tempfile` | Atomic file swapping and rollback backup creation | Crash-Resilient Storage |

---

## 3. Development & Testing Dependencies

The following dependencies are used strictly for local and CI testing; they are never bundled into release distributions or required by downstream consumers:

| Package | Version Constraint | License (SPDX) | Upstream URL | Purpose |
|---|---|---|---|---|
| `pytest` | `>=7.4` | `MIT` | https://github.com/pytest-dev/pytest | Unit and contract test runner |
| `pytest-cov` | `*` | `MIT` | https://github.com/pytest-dev/pytest-cov | Code coverage reporting |

---

## 4. Zero-Copyleft & Governance Affirmation

1. **Zero Copyleft:** `201miles-agent-bridge` contains no GPL, AGPL, LGPL, or CC-BY-SA code.
2. **Permissive License:** The project is licensed under the MIT License ([LICENSE](LICENSE)).
3. **Local-First & Data Sovereignty:** The bridge executes purely on local compute. No telemetry, user data, or tokens are ever egressed without explicit partner routing configuration.
4. **Unprivileged Execution:** All tools and CLI commands run safely in standard user space (`RunAsInvoker`).
