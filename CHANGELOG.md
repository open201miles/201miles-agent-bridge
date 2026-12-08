# Changelog — 201miles-agent-bridge

## Unreleased

### Added
- Pfad B Discoverability & Design (2026-10-30):
  - `SECURITY.md`: Formale bilinguale Sicherheitsrichtlinie (EN/DE) mit 4-stufigen Token-Zonen-Invarianten (Zone 1–4), Zero-Egress-Schutz für Zone 3 & 4, Pfadtraversal-Schutz, unprivilegierter Ausführung und 48h Vulnerability Response SLA.
  - `NOTICE`: Kanonische Urheberrechts- und Ökosystem-Attribution für Lukas Geiger, open201miles und die open201miles Dachorganisation.
  - Sequenzdiagramm für nicht-destruktiven Konfigurations- und Rollback-Lebenszyklus (`PartnerConfigManager`) mit autonumber und Mermaid-Syntaxschutz in `README.md` und `README_de.md`.
  - Shields.io Badges für Code Style (Ruff), Sicherheit (Auditiert / 48h SLA) und Attribution (NOTICE).
  - Neuer Vertragstest `test_security_policy_and_notice_present` in `tests/test_metadata.py` (Gesamtsuite auf 68 Tests erweitert, 100% grün).
- Pfad A Hygiene & CI-Matrix-Härtung:
  - `.github/workflows/ci.yml`: Multi-OS- (Ubuntu, Windows) und Multi-Python- (3.10, 3.11, 3.12, 3.13) CI-Matrix-Workflow mit `ruff check`, Source-Kompilierung, Pytest-Lauf und CLI-Smoke-Test.
  - `tests/test_contract_pep621_ci.py`: Neuer Vertragstest-Satz (4 Tests) zur Validierung von PEP-621-Metadaten, CI-Matrix-Abdeckung, Repository-Hygiene (keine Bytecode- oder Cache-Reste im Root) und CLI-Einstiegspunkt.
- Pfad B Initial Discoverability & Design: Zweisprachige README-Architektur (EN & DE) mit symmetrischer 15-Punkte-Schnellnavigation.
- Shields.io Badges für Lizenz (MIT), Python-Kompatibilität (>=3.10), Null-Abhängigkeiten (stdlib-only), Teststand (68 bestanden), Local-First-Datenschutz, open201miles Ökosystem und open201miles Dachorganisation.
- Mermaid-Architekturdiagramm (System-Flowchart) und Lebenszyklusdiagramm (Delegations-Sequenz) mit striktem Syntaxschutz (HOOK-BANNER-ASSET-01).
- `llms.txt`: Strukturierter Kontext-Index für KI-Assistenten und LLM-Tools.
- `THIRD_PARTY_LICENSES.md`: Vollständiger Drittanbieter-Lizenzaudit (100% permissiv, null Laufzeit-Abhängigkeiten).
- `README.md`: Dokumentation von 4 Zielgruppen ([PERSONA-01] bis [PERSONA-04]), Suchbegriffen (EN/DE) und Vergleichsmatrix.
- `tests/test_metadata.py`: Automatisierte Vertragstests für Metadaten-Integrität, Diagrammsyntax und Versionskonsistenz.
- `pyproject.toml`: Erweiterung um strukturierte `[project.urls]` für Dokumentation, LLM-Index, Lizenzen, Security, Notice, Changelog und Issue-Tracker.

### Security
- Partnernamen werden vor der Verwendung in Dateinamen und Glob-Mustern validiert; Pfadtraversal und Wildcard-Injektion werden abgewiesen.
- Frei übergebene Config-Capabilities akzeptieren nur noch eine kommagetrennte Liste sicherer Identifier.
- Deregistrierung verweigert Änderungen an unvollständigen oder mehrdeutigen Bridge-Blöcken statt fremde Konfigurationszeilen zu löschen.

### Changed
- `pyproject.toml`: Modernisierung der PEP-621-Metadaten (`license = "MIT"` Tabellenformat, `authors`, `classifiers` für Python 3.10–3.13, 20 gesättigte Keywords synchron zu GitHub-Topics, dev-Dependencies um `ruff` erweitert und `[tool.ruff]` Konfiguration ergänzt; Version 1.0.2 strikt eingefroren).
- GitHub-Repository-Präsentation: 20/20 gesättigte Topics und kanonische Homepage `https://github.com/open201miles/201miles-agent-bridge#readme`.
- `RELEASE_GATE.md`: `SECURITY.md` Gate als belegt abgehakt und Stand auf 2026-10-30 aktualisiert.
- `TODO.md`: API-ID 394 als erledigt dokumentiert.
- `README.md`: Section 6 mit Pfad-B-Audit Stand 2026-10-30 und Empfehlungen REC-20261030-01..03 ergänzt.
- `README.md` & `README_de.md`: Teststand-Badge auf 68 aktualisiert und CI-Status-Badge ergänzt.
- Nachrichten- und Request-Dateien verwenden kollisionsresistente Namen und überschreiben sich nicht mehr bei mehreren Schreibvorgängen pro Sekunde.
- `PartnerRegistry.list_active()` berücksichtigt den registrierten Tokenzonen-Schwellenwert.
- Claude-Registrierung schreibt in die Home-Datei `~/CLAUDE.md`; die Runtime-Identität verwendet die Paketversion aus einer gemeinsamen Quelle.
- Registrierung materialisiert die referenzierte Partner-Metadatendatei; Config-Schreibvorgänge ersetzen Dateien atomar.
- CLI-Delegation respektiert eine vorhandene Partner-Registry; Handshakes bleiben bis zur Remote-Bestätigung explizit pending.
- Die unbelegte `service`-Surface wurde aus dem Modulmanifest entfernt.
- Release-Metadaten auf den belegten Zustand `staging` / `public-candidate` zurückgestuft.

### Fix
- PEP-517-Build repariert: `pyproject.toml` nutzt jetzt `setuptools.build_meta` statt des nicht importierbaren Legacy-Backends.
- JSON-Lessons- und Facts-Speicher werden atomar ersetzt; ein unterbrochener
  Schreibvorgang lässt den vorherigen lesbaren Stand erhalten.

## [1.0.2] — 2026-06-26

### Neu
- `PartnerConfigManager` hat jetzt nicht-schreibende Preview-Pfade für Registration und Deregistration.
- CLI ergänzt: `201miles-bridge config status/register/deregister` mit `--preview` und `--no-backup`.
- Echte Partner-Config-Schreibläufe legen standardmäßig Backups unter `<data-dir>/backups/partner-config/` an.

### Fix
- Deregistration entfernt den vollständigen Bridge-Block und bewahrt nachfolgende Top-Level-Konfigurationsabschnitte.
- Preview-/Result-Objekte geben keine bestehenden Partner-Konfigurationsinhalte aus, um Secrets nicht in CLI-JSON zu spiegeln.

## [1.0.1] — 2026-06-25

### Neu
- CLI-Einstieg `201miles-bridge` implementiert: `status`, `delegate`, `health`, `partners list/add/remove`.
- Deutsche README und lokales TODO ergänzt.
- CLI-Smoke-Tests ergänzt.

### Fix
- `pyproject.toml` verweist nicht mehr auf ein fehlendes CLI-Modul.

## [1.0.0] — 2026-06-22
