"""THIRD_PARTY_NOTICES.md must list every locked dependency (regenerate with
scripts/generate_third_party_notices.py after changing requirements)."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _locked(name: str) -> set[str]:
    out = set()
    for line in (ROOT / "backend" / name).read_text().splitlines():
        m = re.match(r"^([A-Za-z0-9_.\-]+)==([^\s\\]+)", line)
        if m:
            out.add((re.sub(r"[-_.]+", "-", m.group(1)).lower(), m.group(2)))
    return out


def test_notices_cover_every_locked_package_and_version():
    text = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    rows = {
        (cells[0].lower(), cells[1])
        for cells in (
            [c.strip() for c in line.strip("|").split("|")]
            for line in text.splitlines()
            if line.startswith("| ")
        )
        if len(cells) >= 4
    }
    missing = sorted((_locked("requirements.txt") | _locked("requirements-ocr.txt")) - rows)
    assert not missing, f"regenerate THIRD_PARTY_NOTICES.md; missing/outdated: {missing[:5]}"


def test_attribution_and_licence_wording():
    text = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    assert "microsoft/markitdown" in text and "not affiliated" in text
    assert "AFFERO" in text.upper() and "pymupdf" in text  # OCR-only copyleft is disclosed
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "trusted by Microsoft" not in readme
    assert "tidak berafiliasi" in readme and "THIRD_PARTY_NOTICES.md" in readme


def test_image_ships_licences_and_footer_links_to_source():
    assert "THIRD_PARTY_NOTICES.md" in (ROOT / "Dockerfile").read_text()
    assert "!THIRD_PARTY_NOTICES.md" in (ROOT / ".dockerignore").read_text()
    html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    assert "github.com/lightnet19/markdownconverter" in html and 'data-i18n="footer.source"' in html
