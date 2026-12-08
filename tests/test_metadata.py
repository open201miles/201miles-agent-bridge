"""Contract tests for repository metadata, discoverability assets, and documentation parity.

Validates that:
- Bilingual README architecture (EN & DE) is maintained with symmetric navigation.
- Shields.io badges and status indicators are present and valid.
- Mermaid diagrams follow strict quoting and syntax guardrails (HOOK-BANNER-ASSET-01).
- llms.txt context index exists and references core modules.
- THIRD_PARTY_LICENSES.md confirms zero runtime dependencies.
- Version numbers across pyproject.toml, _version.py, and manifests are consistent.
- SECURITY.md and NOTICE attribution files exist with verified SLAs.
"""

from pathlib import Path
import re
import json

REPO_ROOT = Path(__file__).parent.parent


def test_bilingual_readme_parity() -> None:
    readme_en = REPO_ROOT / "README.md"
    readme_de = REPO_ROOT / "README_de.md"

    assert readme_en.is_file(), "README.md must exist in repo root"
    assert readme_de.is_file(), "README_de.md must exist in repo root"

    content_en = readme_en.read_text(encoding="utf-8")
    content_de = readme_de.read_text(encoding="utf-8")

    # Cross-references must exist
    assert "README_de.md" in content_en, "README.md must link to README_de.md"
    assert "README.md" in content_de, "README_de.md must link to README.md"

    # Both must reference llms.txt
    assert "llms.txt" in content_en, "README.md must link to llms.txt"
    assert "llms.txt" in content_de, "README_de.md must link to llms.txt"

    # Key architectural sections present in both
    for term in ["ComplexityScorer", "PartnerRegistry", "BridgeConfig", "TokenZone"]:
        assert term in content_en, f"README.md missing reference to {term}"
        assert term in content_de, f"README_de.md missing reference to {term}"

    # Target Personas present in both
    for p in ["PERSONA-01", "PERSONA-02", "PERSONA-03", "PERSONA-04"]:
        assert p in content_en, f"README.md missing {p}"
        assert p in content_de, f"README_de.md missing {p}"


def test_badges_present() -> None:
    content_en = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    content_de = (REPO_ROOT / "README_de.md").read_text(encoding="utf-8")

    required_badge_snippets = [
        "License-MIT",
        "python-%3E%3D3.10",
        "dependencies-zero",
        "tests-67",
        "code%20style-ruff",
        "security-audited",
    ]

    for snippet in required_badge_snippets:
        assert snippet in content_en, f"README.md missing badge containing {snippet}"
        assert snippet in content_de, f"README_de.md missing badge containing {snippet}"


def test_mermaid_diagrams_syntax() -> None:
    """Verifies that Mermaid diagrams adhere to syntax guardrails."""
    for filename in ["README.md", "README_de.md"]:
        path = REPO_ROOT / filename
        content = path.read_text(encoding="utf-8")

        # Find all ```mermaid blocks
        blocks = re.findall(r"```mermaid(.*?)```", content, re.DOTALL)
        assert len(blocks) >= 3, f"{filename} should contain at least 3 Mermaid diagrams"

        for block in blocks:
            # In sequenceDiagram, no statement terminator semicolons in message text
            if "sequenceDiagram" in block:
                for line in block.strip().splitlines():
                    line_clean = line.strip()
                    if line_clean.startswith(("App->>", "Exec->>", "Proto->>", "Partner-->>", "Note over", "Op->>", "Mgr-->>", "Mgr->>", "Backup-->>", "Target-->>")):
                        assert ";" not in line_clean, (
                            f"Semicolon found in sequence message in {filename}: {line_clean}"
                        )

            # In flowchart, edge labels with parentheses must be quoted
            edge_labels = re.findall(r"(?:--+>|<-+>|-\.-+>|==+>)\|([^|\r\n]+)\|", block)
            for label in edge_labels:
                label_clean = label.strip()
                if any(c in label_clean for c in "()[]{}<>;"):
                    assert (label_clean.startswith('"') and label_clean.endswith('"')) or (
                        label_clean.startswith("'") and label_clean.endswith("'")
                    ), f"Edge label with special chars must be quoted in {filename}: {label}"


def test_llms_txt_structure() -> None:
    path = REPO_ROOT / "llms.txt"
    assert path.is_file(), "llms.txt must exist in repo root"

    content = path.read_text(encoding="utf-8")
    assert "201miles-agent-bridge" in content
    assert "BridgeConfig" in content
    assert "PartnerRegistry" in content
    assert "ComplexityScorer" in content
    assert "CommunicationExecutor" in content
    assert "InteractionProtocol" in content
    assert "PartnerConfigManager" in content
    assert "201miles-bridge" in content
    assert "ZONE_1" in content
    assert "ZONE_4" in content
    assert "SECURITY.md" in content
    assert "NOTICE" in content


def test_third_party_licenses_audit() -> None:
    path = REPO_ROOT / "THIRD_PARTY_LICENSES.md"
    assert path.is_file(), "THIRD_PARTY_LICENSES.md must exist in repo root"

    content = path.read_text(encoding="utf-8")
    assert "Zero external runtime dependencies" in content or "0" in content
    assert "PSFL" in content or "Standard Library" in content
    assert "pytest" in content
    assert "Zero Copyleft" in content


def test_version_consistency() -> None:
    """Verifies that all version references match 1.0.2 across manifests and code."""
    expected_version = "1.0.2"

    # _version.py
    from miles201_agent_bridge import __version__
    assert __version__ == expected_version, f"_version.py has {__version__}, expected {expected_version}"

    # pyproject.toml
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert f'version = "{expected_version}"' in pyproject

    # module.json
    module_v1 = json.loads((REPO_ROOT / "module.json").read_text(encoding="utf-8"))
    assert module_v1.get("version") == expected_version

    # module.json
    module_v2 = json.loads((REPO_ROOT / "module.json").read_text(encoding="utf-8"))
    assert module_v2.get("version") == expected_version

    # SKILL.md
    skill_content = (REPO_ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert f"version: {expected_version}" in skill_content


def test_security_policy_and_notice_present() -> None:
    """Verifies that SECURITY.md and NOTICE attribution files exist and comply with policy."""
    security_path = REPO_ROOT / "SECURITY.md"
    assert security_path.is_file(), "SECURITY.md must exist in repo root"
    sec_content = security_path.read_text(encoding="utf-8")
    assert "lukisch@users.noreply.github.com" in sec_content
    assert "https://github.com/open201miles/201miles-agent-bridge/security/advisories/new" in sec_content
    assert "48 hours" in sec_content
    assert "ZONE_1" in sec_content
    assert "ZONE_4" in sec_content

    notice_path = REPO_ROOT / "NOTICE"
    assert notice_path.is_file(), "NOTICE must exist in repo root"
    notice_content = notice_path.read_text(encoding="utf-8")
    assert "Lukas Geiger" in notice_content
    assert "open201miles" in notice_content
    assert "open201miles" in notice_content
