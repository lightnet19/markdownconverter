"""Guards for the CI security tooling: scanner images stay pinned by digest and the config parses."""

import re
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parent.parent
TOOLS = ["gitleaks", "trivy"]


@pytest.mark.parametrize("tool", TOOLS)
def test_scanner_image_is_pinned_by_tag_and_digest(tool):
    text = (ROOT / ".github" / "tools" / tool / "Dockerfile").read_text(encoding="utf-8")
    froms = re.findall(r"^FROM\s+(\S+)$", text, re.M)
    assert len(froms) == 1
    assert re.fullmatch(r"ghcr\.io/[\w./-]+:v?\d+\.\d+\.\d+@sha256:[0-9a-f]{64}", froms[0]), froms[
        0
    ]


def test_dependabot_watches_the_scanner_images():
    cfg = yaml.safe_load((ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8"))
    docker_dirs = {u["directory"] for u in cfg["updates"] if u["package-ecosystem"] == "docker"}
    assert {"/.github/tools/gitleaks", "/.github/tools/trivy"} <= docker_dirs


def test_workflow_runs_the_scanners_without_third_party_actions():
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    assert {"security", "secrets", "docker"} <= set(wf["jobs"])
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "gitleaks:ci git" in text
    assert "trivy:ci config" in text
    assert "trivy:ci image" in text
    # Scanners run from images pinned by digest; no gitleaks/trivy marketplace actions.
    assert not re.search(r"uses:\s*(aquasecurity|gitleaks)/", text)
    secrets_job = yaml.dump(wf["jobs"]["secrets"])
    assert "fetch-depth: 0" in secrets_job


def test_gitleaks_config_parses_and_extends_defaults():
    cfg = tomllib.loads((ROOT / ".gitleaks.toml").read_text(encoding="utf-8"))
    assert cfg["extend"]["useDefault"] is True
    fake_keys = cfg["allowlists"][0]
    # Both conditions must hold, so a real-looking secret in a test file is still reported.
    assert fake_keys["condition"] == "AND"
    assert fake_keys["paths"] and fake_keys["regexes"]
    pattern = re.compile(fake_keys["regexes"][0])
    assert pattern.fullmatch("sk-test12345")
    assert any("AUDIT_DAN_RENCANA_PERBAIKAN" in p for p in fake_keys["paths"])
    assert not pattern.fullmatch("sk-proj-AbC123xyz987REALLOOKINGkey")


def test_trivyignore_exists():
    assert (ROOT / ".trivyignore").is_file()


def test_runtime_image_upgrades_os_packages_before_dropping_privileges():
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    runtime = text.split("# --- Runtime ---")[1]
    assert "apt-get -y --no-install-recommends upgrade" in runtime
    assert "rm -rf /var/lib/apt/lists/*" in runtime
    # Package upgrades need root, so they must come before the unprivileged USER line.
    assert runtime.index("apt-get") < runtime.index("USER app")


def test_eslint_tooling_is_exactly_pinned_and_locked():
    import json

    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    assert pkg["private"] is True
    for name, version in pkg["devDependencies"].items():
        assert re.fullmatch(r"\d+\.\d+\.\d+", version), (name, version)
    assert (ROOT / "package-lock.json").is_file()
    assert (ROOT / "eslint.config.js").is_file()
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "npm ci --ignore-scripts" in text and "npm run lint:js" in text
