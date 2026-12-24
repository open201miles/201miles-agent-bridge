# Security Policy / Sicherheitsrichtlinie

> **Response times:** This is a small open-source project. All response times named in this repository are goals, not commitments.
>
> **Antwortzeiten:** Dies ist ein kleines Open-Source-Projekt. Alle in diesem Repository genannten Antwortzeiten sind Ziele, keine Zusagen.

## English

### Execution Safety, Local-First Isolation, and Privacy Invariants

`201miles-agent-bridge` coordinates autonomous and heterogeneous AI partner agents with strict fail-safe privacy and safety invariants:

1. **Zero External Runtime Dependencies**: Pure Python standard library only (`sqlite3`, `pathlib`, `json`, `dataclasses`, `argparse`). Zero supply-chain attack surface from third-party runtime packages.
2. **Four-Tier Token Zone Governance**:
   - `ZONE_1` (Public / Cloud): General open-source queries and non-confidential requests.
   - `ZONE_2` (Low-Cost / Free): Budget-constrained preprocessing.
   - `ZONE_3` (Local-Only): Strict zero-egress offline dispatch (e.g. local Ollama runtime). No external network requests are emitted.
   - `ZONE_4` (Sensitive / Human): Mandatory human-in-the-loop escalation. Cloud AI execution is completely blocked.
3. **Safe Path Traversal Defense**: All partner identifiers and event tokens are strictly validated against alphanumeric character restrictions (`[a-z0-9_-]`). Traversal attempts (`../`, `..\\`) and wildcard injection are rejected before filesystem operations.
4. **Non-Destructive Configuration Management**: Automated modifications to host agent configurations (`~/CLAUDE.md`, etc.) provide a dry-run preview mode (`--preview`) and create automatic timestamped rollback snapshots under `<data-dir>/backups/partner-config/`.
5. **Collision-Resilient Event Workspaces**: Event messages use nanosecond timestamps and cryptographically secure random nonces to prevent overwrite races during high-frequency dispatch.

### Supported Versions

| Version | Supported | Status |
|---|---|---|
| `1.0.x` | :white_check_mark: | Active public release line |
| `< 1.0.0` | :x: | Legacy pre-release prototypes |

### Reporting a Vulnerability

If you discover a security vulnerability, token leakage risk, path traversal bug, or redaction flaw, please report it privately to the maintainers rather than opening a public issue:

- **Primary Maintainer**: [kontakt@lukas-geiger-ai.de](mailto:kontakt@lukas-geiger-ai.de)
- **GitHub Security Advisories**: [Open a Private Advisory](https://github.com/open201miles/201miles-agent-bridge/security/advisories/new)
- **Response SLA**: Initial triage and acknowledgment within 48 hours.

---

## Deutsch

### Ausführungssicherheit, Local-First Isolation und Datenschutz-Invarianten

`201miles-agent-bridge` koordiniert autonome und heterogene Partneragenten unter Einhaltung strikter Sicherheits- und Datenschutzregeln:

1. **Null externe Laufzeitabhängigkeiten**: Basiert ausschließlich auf der Python-Standardbibliothek (`sqlite3`, `pathlib`, `json`, `dataclasses`, `argparse`). Keine Supply-Chain-Angriffsfläche durch fremde Laufzeitpakete.
2. **Vierstufige Token-Zonen-Governance**:
   - `ZONE_1` (Öffentlich / Cloud): Allgemeine Anfragen und nicht-vertraulicher Code.
   - `ZONE_2` (Niedrigkosten / Frei): Kostenbewusste Hintergrundverarbeitung.
   - `ZONE_3` (Lokal): Strikte Zero-Egress-Ausführung (z. B. lokales Ollama). Es erfolgt keinerlei externer Netzwerkverkehr.
   - `ZONE_4` (Sensibel / Mensch): Zwingende Weiterleitung an den menschlichen Operator. Cloud-KI-Dispatch ist vollständig gesperrt.
3. **Schutz vor Pfadtraversal**: Sämtliche Partner- und Dateinamen werden gegen ein alphanumerisches Alphabet (`[a-z0-9_-]`) validiert. Pfadmanipulationen (`../`, `..\\`) und Wildcard-Injektionen werden fail-closed abgewiesen.
4. **Nicht-destruktive Konfigurationsverwaltung**: Automatisierte Änderungen an Host-Dateien (`~/CLAUDE.md` etc.) bieten einen isolierten Vorschaumodus (`--preview`) und legen vor jedem Schreibvorgang automatische Rollback-Backups unter `<data-dir>/backups/partner-config/` an.
5. **Kollisionsresistente Arbeitsbereiche**: Ereignisdateien nutzen Nanosekunden-Zeitstempel und Zufalls-Nonces, um Race-Conditions bei parallelem Nachrichtenaustausch auszuschließen.

### Unterstützte Versionen

| Version | Unterstützt | Status |
|---|---|---|
| `1.0.x` | :white_check_mark: | Aktive öffentliche Release-Linie |
| `< 1.0.0` | :x: | Frühe Vorabprototypen |

### Sicherheitslücke melden

Wenn Sie eine Sicherheitslücke, Token-Exfiltration oder einen Traversal-Fehler feststellen, melden Sie diese bitte vertraulich an die Maintainer:

- **Maintainer**: [kontakt@lukas-geiger-ai.de](mailto:kontakt@lukas-geiger-ai.de)
- **GitHub Security Advisories**: [Privaten Sicherheitsbericht öffnen](https://github.com/open201miles/201miles-agent-bridge/security/advisories/new)
- **Reaktionszeit (SLA)**: Erste Rückmeldung möglichst innerhalb von 48 Stunden.
