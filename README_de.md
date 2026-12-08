<img src="assets/banner.png" width="100%" alt="201miles Agent Bridge banner">

# 201miles Agent Bridge

[![CI](https://github.com/open201miles/201miles-agent-bridge/actions/workflows/ci.yml/badge.svg)](https://github.com/open201miles/201miles-agent-bridge/actions/workflows/ci.yml)
[![Lizenz: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-%3E%3D3.10-blue.svg)](https://www.python.org/)
[![Abhängigkeiten: Null](https://img.shields.io/badge/dependencies-zero%20(stdlib%20only)-brightgreen.svg)](pyproject.toml)
[![Tests: 67 bestanden](https://img.shields.io/badge/tests-67%20passed%20%7C%20100%25%20green-brightgreen.svg)](tests/)
[![Architektur: Multi-Agenten Bridge](https://img.shields.io/badge/architecture-multi--agent%20bridge-informational.svg)](README_de.md)
[![Datenschutz: Local-First](https://img.shields.io/badge/Privacy-Local--First%20%7C%20Zero--Egress-success.svg)](THIRD_PARTY_LICENSES.md)
[![Ökosystem: open201miles](https://img.shields.io/badge/open201miles-Ecosystem-blue.svg)](https://github.com/open201miles)
[![Dachorganisation: open201miles](https://img.shields.io/badge/ecosystem-open201miles-purple.svg)](https://github.com/open201miles)
[![Status: Staging Kandidat](https://img.shields.io/badge/status-staging%20%7C%20candidate-orange.svg)](RELEASE_GATE.md)
[![Code-Stil: Ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Sicherheit: Auditiert](https://img.shields.io/badge/security-audited%20%7C%2048h%20SLA-blue.svg)](SECURITY.md)
[![Attribution: NOTICE](https://img.shields.io/badge/attribution-NOTICE-informational.svg)](NOTICE)

Eigenständige, abhängigkeitsfreie Partner-Laufzeitschicht — aus BACH extrahiert und nutzerneutral aufgebaut.

Verwaltet und koordiniert unterschiedliche Partneragenten (Gemini, Claude, GPT, Ollama, Human) ohne jede BACH-Abhängigkeit. Funktioniert in jedem Python-Projekt ab Version 3.10 und basiert ausschließlich auf der Python-Standardbibliothek.

**Status:** Öffentliches Release. Die Laufzeitumgebung ist voll funktionsfähig und getestet; kanonische Quelle ist das private Repository `open201miles/201miles-agent-bridge`. Öffentlich bereitgestellt unter `open201miles`. Der verbindliche Bereitschaftsstand steht in [`RELEASE_GATE.md`](RELEASE_GATE.md).

**🇬🇧 English Version:** [README.md](README.md) | **🤖 LLM Index:** [`llms.txt`](llms.txt)

---

## Schnellnavigation

- [Architektur & Komponentenmodell](#architektur--komponentenmodell)
- [Delegations- & Routing-Lebenszyklus](#delegations--und-routing-lebenszyklus)
- [Konfigurations- & Rollback-Lebenszyklus](#konfigurations--und-rollback-lebenszyklus)
- [Komponenten & Zuständigkeiten](#komponenten--zust%C3%A4ndigkeiten)
- [Installation](#installation)
- [Schnellstart](#schnellstart)
- [CLI-Referenz](#cli-referenz)
- [Workspace-Struktur](#workspace-struktur)
- [Token-Zonen & Datenschutzmodell](#token-zonen--datenschutzmodell)
- [Zielgruppen & Auffindbarkeit](#zielgruppen--auffindbarkeit)
- [Vergleichsmatrix gegenüber Alternativen](#vergleichsmatrix-gegen%C3%BCber-alternativen)
- [Herkunft & Entkopplung](#herkunft--entkopplung)
- [Optionale Adapter](#optionale-adapter)
- [Drittanbieter-Lizenzen & Compliance](#drittanbieter-lizenzen--compliance)
- [Tests & Verifikation](#tests--verifikation)

---

## Architektur & Komponentenmodell

Die Bridge stellt eine unvoreingenommene, modulare Koordinationsschicht bereit. Sämtliche Pfadkonfigurationen werden explizit über `BridgeConfig` injiziert, sodass keine lokalen Hostpfade hardcodiert oder nach außen weitergegeben werden.

```mermaid
graph TD
    User["Nutzer / Client-Anwendung"]
    CLI["CLI-Werkzeug (201miles-bridge)"]

    subgraph BridgeCore["201miles-agent-bridge Kern (nur stdlib)"]
        Config["BridgeConfig<br/>(Pfadinjektion & Umgebungsvariablen)"]
        Scorer["ComplexityScorer<br/>(Score 0-100 & Modellauswahl)"]
        Registry["PartnerRegistry<br/>(SQLite CRUD & Token-Zonen-Abfragen)"]
        Executor["CommunicationExecutor<br/>(Muster-Routing & Health-Checks)"]
        Protocol["InteractionProtocol<br/>(Handshake, DNA-Tracking & Speicher)"]
        ConfigMgr["PartnerConfigManager<br/>(Sichere Vorschau & Konfig-Updates)"]
    end

    subgraph StorageWorkspaces["Speicher & Arbeitsbereiche"]
        DB[("SQLite DB (bridge.db)")]
        DiskStorage["JsonFileBackend<br/>(lessons.json, facts.json, identity.json)"]
        PartnerWS["Partner-Workspaces<br/>(partners/partner/inbox, outbox, workspace)"]
        Backups["Konfig-Backups<br/>(backups/partner-config/)"]
    end

    subgraph Partners["Koordiniertes Partner-Ökosystem"]
        Claude["Claude (Anthropic)<br/>(Cloud / Hohe Komplexität)"]
        Gemini["Gemini (Google)<br/>(Cloud / Hohe Rigorosität)"]
        GPT["GPT / Codex (OpenAI)<br/>(Cloud / Architektur)"]
        Ollama["Ollama (Lokal)<br/>(Zero-Egress / Zone 3)"]
        Human["Menschlicher Operator<br/>(Zone 4 Fallback)"]
    end

    User -->|"Python-API-Aufrufe"| Scorer
    CLI -->|"Kommandozeilen-Aufruf"| Scorer
    User -->|"Direkte Ausführung"| Executor
    CLI -->|"Konfigurationsverwaltung"| ConfigMgr

    Config -.->|"Injiziert Pfade"| Registry
    Config -.->|"Injiziert Pfade"| Executor
    Config -.->|"Injiziert Pfade"| Protocol
    Config -.->|"Injiziert Pfade"| ConfigMgr

    Scorer -->|"Filtert berechtigte Partner"| Registry
    Executor -->|"Leitet Anfragen weiter"| Protocol
    Registry -->|"Persistiert Zustand"| DB
    Protocol -->|"Atomare JSON-Schreibläufe"| DiskStorage
    Protocol -->|"Nachrichtenaustausch"| PartnerWS
    ConfigMgr -->|"Erstellt sichere Rollback-Backups"| Backups

    Executor -->|"Muster-basiertes Routing"| Claude
    Executor -->|"Muster-basiertes Routing"| Gemini
    Executor -->|"Muster-basiertes Routing"| GPT
    Executor -->|"HTTP-Health & lokales Routing"| Ollama
    Executor -->|"Outbox-Eskalation"| Human
```

---

## Delegations- & Routing-Lebenszyklus

Das folgende Sequenzdiagramm veranschaulicht, wie eine Aufgabe auf Komplexität bewertet, mit den verfügbaren Partnern der gewählten Token-Zone abgeglichen und über atomare Outbox-Dateien zugestellt wird.

```mermaid
sequenceDiagram
    autonumber
    participant App as "Client / CLI"
    participant Scorer as "ComplexityScorer"
    participant Reg as "PartnerRegistry"
    participant Exec as "CommunicationExecutor"
    participant Proto as "InteractionProtocol"
    participant Partner as "Partner-Agent (z.B. Ollama/Claude)"

    App->>Scorer: delegate(task, zone=TokenZone.ZONE_1)
    Note over Scorer: Komplexitäts-Score (0-100) berechnen - Modell-Tier wählen
    Scorer->>Reg: list_active(zone=TokenZone.ZONE_1)
    Reg-->>Scorer: Aktive Online-Partner zurückgeben
    Note over Scorer: Empfehlung nach verfügbaren Fähigkeiten filtern
    Scorer-->>App: DelegationResult(model, partner, score, breakdown)

    App->>Exec: route(message, partner="ollama")
    Exec->>Proto: send_request(partner="ollama", request_data)
    Note over Proto: Partnername validieren - Pfadtraversal verhindern
    Proto->>Partner: Anfragepaket an Partner-Outbox/Endpunkt zustellen
    Partner-->>Proto: Handshake / Ergebnisbestätigung liefern
    Proto-->>Exec: RouteResult(success=true, routed_to="ollama")
    Exec-->>App: Abgeschlossene Ausführungsantwort
```

---

## Konfigurations- & Rollback-Lebenszyklus

Das folgende Sequenzdiagramm veranschaulicht das nicht-destruktive Konfigurationsprotokoll des `PartnerConfigManager`. Es ermöglicht Operatoren die isolierte Trockenlauf-Prüfung via `--preview`, sichert vor jedem Schreibvorgang automatisch zeitgestempelte Rollback-Snapshots und bindet verwaltete Bridge-Blöcke sicher in Host-Konfigurationsdateien (z. B. `~/CLAUDE.md`) ein.

```mermaid
sequenceDiagram
    autonumber
    participant Op as "Operator / CLI (201miles-bridge)"
    participant Mgr as "PartnerConfigManager"
    participant Backup as "Backup-Speicher (<data-dir>/backups/)"
    participant Target as "Agenten-Konfigurationsdatei (z. B. ~/CLAUDE.md)"

    Op->>Mgr: "config register claude --preview"
    Note over Mgr: Agentendatei erkennen & Bridge-Markerblock generieren
    Mgr-->>Op: "PreviewResult(diff_preview, no_write=True)"

    Op->>Mgr: "config register claude"
    Note over Mgr: Integrität der bestehenden Konfiguration validieren
    Mgr->>Backup: "Zeitgestempelten Rollback-Snapshot anlegen"
    Backup-->>Mgr: "Backup verifiziert"
    Mgr->>Target: "Bridge-Markerblock atomar injizieren"
    Target-->>Mgr: "Schreibzugriff bestätigt"
    Mgr-->>Op: "ConfigResult(success=True, backup_path)"
```

---

## Komponenten & Zuständigkeiten

| Modul | Primäre Klasse | Zuständigkeit |
|---|---|---|
| `config.py` | `BridgeConfig` | Injizierbarer Pfad-Container (Standard `~/.201miles-agent-bridge/`, steuerbar via `MILES201_BRIDGE_DATA_DIR`) |
| `models.py` | Datenmodelle & Enums | Geteilte Dataclasses: `PartnerInfo`, `PartnerStatus`, `TokenZone`, `DelegationResult`, `RouteResult` |
| `registry.py` | `PartnerRegistry` | SQLite-CRUD (`bridge.db`) für Partner-Registrierungen, Erfolgsquoten-Tracking und Zonen-Abfragen |
| `communication.py` | `CommunicationExecutor` | Muster-basiertes Routing, HTTP/MCP Health-Checks und Ausfall-Fallback via Outbox |
| `protocol.py` | `InteractionProtocol` | Handshake, Datenpaket-Transfer, DNA-Tracking und `StorageBackend` (`JsonFileBackend` Standard) |
| `config_adapter.py` | `PartnerConfigManager` | Erkennt installierte LLM-Agenten (Claude, Gemini, Ollama), schreibt Bridge-Konfigurationen mit Vorschau und Backups |
| `delegation.py` | `ComplexityScorer` | Heuristischer Komplexitäts-Score (0–100), Modell-Empfehlung (haiku/sonnet/opus), Partner-Zuordnung |
| `_cli.py` | `main` | Eigenständiges CLI `201miles-bridge` für Status, Delegation, Health-Checks und Konfigurationspflege |

Partner-Bezeichner in Protokoll- und Outbox-Dateien sind strikt auf sichere alphanumerische Zeichen beschränkt (`[a-z0-9_-]`). Dateinamen enthalten Nanosekunden-Zeitstempel und Zufalls-Nonces, um Kollisionen zuverlässig auszuschließen.

---

## Installation

```bash
# Lokal im entwicklungsfähigen Modus installieren
pip install -e .

# Oder direkt im eigenen Projekt importieren (keinerlei Drittanbieter-Abhängigkeiten!)
```

---

## Schnellstart

```python
from miles201_agent_bridge import BridgeConfig, PartnerRegistry, ComplexityScorer, TokenZone

# 1. Konfiguration mit injiziertem Speicherverzeichnis initialisieren
cfg = BridgeConfig()      # oder: BridgeConfig(data_dir=Path("/benutzerdefinierter/pfad"))

# 2. Partner abfragen oder registrieren
registry = PartnerRegistry(cfg)

# 3. Aufgabenkomplexität bewerten und delegieren
scorer = ComplexityScorer()
result = scorer.delegate("Implementiere eine REST-API mit JWT-Authentifizierung", zone=TokenZone.ZONE_1)

print(f"Empfohlenes Modell:  {result.recommended_model}")    # "opus"
print(f"Empfohlener Partner: {result.recommended_partner}")  # "gpt"
print(f"Komplexitätswert:    {result.complexity_score}")      # z.B. 65
```

---

## CLI-Referenz

Das Paket stellt das CLI-Werkzeug `201miles-bridge` bereit:

```bash
# Status und Datenverzeichnis abfragen
201miles-bridge status

# Aufgabe mit Token-Zonenfilter delegieren
201miles-bridge delegate "Implementiere eine REST-API mit JWT-Auth" --zone 1

# Partner verwalten
201miles-bridge partners list
201miles-bridge partners add gemini --cost-tier free --status online

# Partner-Gesundheitsprüfung
201miles-bridge health ollama

# Sichere Partner-Konfigurationsverwaltung
201miles-bridge config status
201miles-bridge config register claude --preview
201miles-bridge config register claude
201miles-bridge config deregister claude --preview
```

Alle Befehle akzeptieren `--data-dir <pfad>` vor dem Subcommand. Ohne explizite Angabe liegen die Laufzeitdaten unter `~/.201miles-agent-bridge/`.

`config register` und `config deregister` sind explizite Schreiboperationen für Claude/Gemini/Ollama Konfigurationsdateien. Die Option `--preview` visualisiert vorab den Bridge-Block, ohne bestehende Inhalte preiszugeben. Reale Schreibvorgänge erstellen automatisch zeitgestempelte Backups unter `<data-dir>/backups/partner-config/`.

---

## Workspace-Struktur

```
partners/
├── claude/
│   ├── inbox/
│   ├── outbox/
│   ├── workspace/
│   └── partner_config.json
├── gemini/   (identische Struktur)
└── ollama/   (identische Struktur)
```

---

## Token-Zonen & Datenschutzmodell

Zur Vermeidung von Datenlecks unterteilt `201miles-agent-bridge` Anfragen in vier verbindliche Governance-Ebenen:

| Token-Zone | Bezeichner | Datenschutz-Niveau | Berechtigte Partner | Typischer Einsatzzweck |
|---|---|---|---|---|
| **Zone 1** | `ZONE_1` | Öffentlich / Cloud | Alle Online-Partner (Claude, Gemini, GPT, Ollama) | Öffentlicher Quellcode, offene Dokumentation, unkritische Fragen |
| **Zone 2** | `ZONE_2` | Kostenoptimiert / Frei | Partner mit `cost_tier` `free` oder `low` | Umfangreiche Batch-Vorverarbeitung, Hintergrund-Zusammenfassungen |
| **Zone 3** | `ZONE_3` | Rein Lokal | Ausschließlich lokale Offline-Runtimes (z.B. Ollama) | Proprietärer Quellcode, vertrauliche Daten, Zero-Egress-Richtlinien |
| **Zone 4** | `ZONE_4` | Hochsensibel / Mensch | Nur menschliche Ansprechpartner (kein KI-Dispatch) | Secrets-Handling, Zugangsdaten, finale Freigaben und Genehmigungen |

---

## Zielgruppen & Auffindbarkeit

### [PERSONA-01] Multi-Agenten-Systemarchitekten & KI-Ingenieure
- **Ziel:** Koordination heterogener KI-Agenten-Teams (Gemini, Claude, GPT, Ollama) ohne Framework-Overhead.
- **Mehrwert:** Minimalistischer stdlib-Kern, SQLite-Partnerregister und flexible Outbox-Kommunikation.

### [PERSONA-02] Datenschutzbewusste & Air-Gapped-Entwickler
- **Ziel:** Sichere Ausführung von KI-Workflows in isolierten Umgebungen ohne Cloud-Token-Abfluss.
- **Mehrwert:** Strikte Token-Zone 3 (nur lokales Ollama) und Zone 4 (nur Mensch), lokale SQLite-Speicherung, null Telemetrie.

### [PERSONA-03] Enterprise-Automatisierer & DevOps-Compliance-Officers
- **Ziel:** Sichere Einbindung von KI-Werkzeugen auf Arbeitsplatzrechnern ohne destruktive Konfigurationsüberschreibungen.
- **Mehrwert:** Zerstörungsfreie Vorschau (`--preview`) und automatische Rollback-Sicherungen vor allen Schreibvorgängen.

### [PERSONA-04] Tool-Entwickler & MCP-Integratoren
- **Ziel:** Programmatische Entscheidung zwischen schnellen/günstigen Modellen und tiefen Reasoning-Modellen.
- **Mehrwert:** Heuristischer `ComplexityScorer` (0–100) in Submillisekunden ohne externe API-Kosten.

---

## Vergleichsmatrix gegenüber Alternativen

| Funktion / Dimension | `201miles-agent-bridge` | Schwere Cloud-Frameworks (LangChain / CrewAI) | Monolithische Tools (BACH-Altkern) | Ad-Hoc Skripte & Shell-Tools |
|---|---|---|---|---|
| **Laufzeit-Abhängigkeiten** | **0 (Nur Stdlib)** | 50+ Drittanbieter-Pakete | Stark gekoppelt | 0 |
| **Local-First / Zero-Egress** | **Nativ (Zone 3 & 4)** | Kompliziert konfigurierbar | Lokal orientiert | Ad-hoc |
| **Datenschutz & Token-Zonen** | **4 Token-Zonen** | Typischerweise Cloud-First | Keine | Manuell |
| **Komplexitätsbewertung** | **Integrierte Heuristik (0-100)** | LLM-basiert (langsam & teuer) | Starr | Keine |
| **Zustandspersistierung** | **SQLite + Atomares JSON** | Schwere Vektordatenbanken | SQLite (fest an bach.db) | Lose Textdateien |
| **Konfig-Vorschau & Backups** | **Native Vorschau + Backups** | Keine | Keine | Keine |
| **Duale Schnittstelle (CLI + API)** | **Volle Parität** | Teilweise / Nur Python | Skriptbasiert | Fragmentiert |
| **Plattformunabhängigkeit** | **Windows, macOS, Linux** | Binäre OS-Wheels nötig | Linux/WSL-Fokus | Shell-spezifisch |

---

## Herkunft & Entkopplung

Aus BACH (`github.com/open201miles/bach`) extrahiert, lizenziert unter MIT.
Vollständig entfernte BACH-Kopplungen:

- `from .base import BaseHandler` / `_canonical_db` (partner.py)
- `BACH_ROOT`-Pfadableitung + `DATA_DIR/DB_PATH/MESSAGES_DIR` (communication.py)
- Direkter `BACH_DB`-SQLite-Zugriff in `_import_lessons/facts_from_db` (interaction_protocol.py)
- `from hub._services.delegation.strecken_analyse import …` (complexity_scorer.py)
- `# BACH Integration`-Marker + `[BACH_ROOT_PATH]` (partner_config_manager.py)
- Hardcodierte `SIGNATURE_FILES = ["SKILL.md","bach.py"]` (jetzt konfigurierbar)
- Hardcodierte `_get_default_scan_paths` (hostspezifische lokale Pfade) (entfernt)

---

## Optionale Adapter

- **clutch** (`StreckenAnalyse`): Erweiterte Task-Profiling-Engine. Als Adapter-Hinweis in `delegation.py` dokumentiert.
- **USMC**: Alternatives `StorageBackend` für persistentes Gedächtnis. Als Adapter-Hinweis in `protocol.py` dokumentiert.

Beide Adapter bleiben vollständig optional und werden **nicht** standardmäßig importiert.

---

## Drittanbieter-Lizenzen & Compliance

`201miles-agent-bridge` setzt auf strikte Unabhängigkeit und 100% permissive Lizenzen:
- **Laufzeit:** Null externe Abhängigkeiten (ausschließlich Python-Standardbibliothek).
- **Lizenz:** MIT-Lizenz ([LICENSE](LICENSE)).
- **Audit-Bericht:** Vollständige SPDX-Übersicht und Prüfung in [`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md).

---

## Tests & Verifikation

```bash
# Vollständige Test-Suite ausführen (Unit-Tests, CLI-Smoke-Tests und Metadaten-Vertragstests)
PYTHONIOENCODING=utf-8 python -m pytest tests/ -v
```
