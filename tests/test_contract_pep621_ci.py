"""Contract tests for PEP 621 metadata, CI matrix hardening, and repo hygiene.

Validates that:
- pyproject.toml strictly adheres to PEP 621 / PEP 639 metadata specifications (authors, classifiers, keywords, SPDX license).
- CI workflow .github/workflows/ci.yml exists and enforces multi-OS and multi-version testing.
- Repository root maintains clean hygiene (no untracked bytecode or temporary artifacts).
- CLI entrypoint contract remains functional and smoke-testable.
"""

from pathlib import Path
import sys

REPO_ROOT = Path(__file__).parent.parent

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib  # type: ignore[no-redef]


def test_pep621_metadata_contract() -> None:
    pyproject_path = REPO_ROOT / "pyproject.toml"
    assert pyproject_path.is_file(), "pyproject.toml must exist in repo root"

    with pyproject_path.open("rb") as f:
        data = tomllib.load(f)

    project = data.get("project", {})
    assert project.get("name") == "201miles-agent-bridge"
    assert project.get("version") == "1.0.2"
    assert "Standalone partner-runtime layer" in project.get("description", "")
    assert project.get("readme") == "README.md"
    assert project.get("requires-python") == ">=3.10"

    # License string check (PEP 639)
    assert project.get("license") == "MIT", "PEP 639 license must be SPDX string 'MIT'"

    # Authors check
    authors = project.get("authors", [])
    assert any("Lukas Geiger" in a.get("name", "") for a in authors)

    # Keywords check
    keywords = project.get("keywords", [])
    assert len(keywords) >= 5
    for expected_kw in ["agents", "multi-agent", "orchestration", "zero-dependency"]:
        assert expected_kw in keywords, f"Keyword '{expected_kw}' missing from pyproject.toml"

    # Classifiers check (no legacy License classifier alongside PEP 639)
    classifiers = project.get("classifiers", [])
    assert not any(c.startswith("License :: OSI Approved") for c in classifiers)
    for py_ver in ["3.10", "3.11", "3.12", "3.13"]:
        assert f"Programming Language :: Python :: {py_ver}" in classifiers

    # CLI script declaration
    scripts = project.get("scripts", {})
    assert scripts.get("201miles-bridge") == "miles201_agent_bridge._cli:main"


def test_ci_workflow_matrix_contract() -> None:
    ci_workflow_path = REPO_ROOT / ".github" / "workflows" / "ci.yml"
    assert ci_workflow_path.is_file(), ".github/workflows/ci.yml must exist"

    content = ci_workflow_path.read_text(encoding="utf-8")
    assert "name: CI" in content
    assert "branches: [main]" in content
    assert "permissions:" in content
    assert "contents: read" in content

    # OS matrix coverage
    assert "ubuntu-latest" in content
    assert "windows-latest" in content

    # Python version matrix coverage
    for ver in ['"3.10"', '"3.11"', '"3.12"', '"3.13"']:
        assert ver in content, f"CI matrix missing Python version {ver}"

    # Essential verification steps
    assert "ruff check" in content
    assert "compileall" in content
    assert "pytest" in content
    assert "miles201_agent_bridge._cli --help" in content


def test_repo_hygiene_and_clean_tree() -> None:
    # Verify no accidental compiled or temp files in root
    forbidden_suffixes = [".pyc", ".pyo", ".pyd", ".orig", ".bak", ".tmp"]
    for path in REPO_ROOT.iterdir():
        if path.is_file():
            assert path.suffix not in forbidden_suffixes, f"Hygiene violation: {path.name} in root"
            assert path.name not in ["Thumbs.db", ".DS_Store"], f"Hygiene violation: {path.name}"

    # Verify .gitignore rules
    gitignore_path = REPO_ROOT / ".gitignore"
    assert gitignore_path.is_file(), ".gitignore must exist"
    gi_content = gitignore_path.read_text(encoding="utf-8")
    for pattern in ["__pycache__/", "*.egg-info/", "dist/", "build/", ".pytest_cache/", "LOCK*.txt"]:
        assert pattern in gi_content, f".gitignore missing pattern: {pattern}"


def test_cli_smoke_contract(capsys) -> None:
    from miles201_agent_bridge._cli import main
    import pytest

    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0

    captured = capsys.readouterr()
    assert "201miles-bridge" in captured.out or "usage" in captured.out.lower()
