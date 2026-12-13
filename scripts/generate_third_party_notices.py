#!/usr/bin/env python3
"""Generate THIRD_PARTY_NOTICES.md from the locked dependencies.

Run it inside an environment where BOTH lock files are installed, so licence metadata is available
for every locked package (requirements-ocr.txt alone is not a superset of requirements.txt):

    python -m venv /tmp/lic
    /tmp/lic/bin/pip install --require-hashes -r backend/requirements.txt -r backend/requirements-ocr.txt
    /tmp/lic/bin/python scripts/generate_third_party_notices.py > THIRD_PARTY_NOTICES.md

Licences come from each package's own metadata. Anything ambiguous is printed as written by the
package ("see package") rather than guessed; review those by hand.
"""

import importlib.metadata as md
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STRONG_COPYLEFT = re.compile(r"\b(AGPL|GPL|LGPL|MPL|EPL|CDDL)\b", re.I)


def locked(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in path.read_text().splitlines():
        m = re.match(r"^([A-Za-z0-9_.\-]+)==([^\s\\]+)", line)
        if m:
            out[re.sub(r"[-_.]+", "-", m.group(1)).lower()] = m.group(2)
    return out


def license_of(name: str) -> str:
    meta = md.distribution(name).metadata
    expr = (meta.get("License-Expression") or "").strip()
    if expr:
        return expr
    lic = (meta.get("License") or "").strip()
    if lic and len(lic) <= 80 and "\n" not in lic:
        return lic
    classes = [
        c.split("::")[-1].strip()
        for c in (meta.get_all("Classifier") or [])
        if c.startswith("License ::") and "OSI Approved" not in c.split("::")[-1]
    ]
    return "; ".join(classes) or "see package"


def main() -> None:
    runtime = locked(ROOT / "backend" / "requirements.txt")
    ocr = locked(ROOT / "backend" / "requirements-ocr.txt")
    rows = []
    for name, version in sorted({**ocr, **runtime}.items()):
        try:
            lic = license_of(name)
        except md.PackageNotFoundError:
            sys.exit(f"{name} is not installed; install requirements-ocr.txt first")
        scope = "runtime" if name in runtime else "OCR build only"
        rows.append((name, version, lic, scope))

    copyleft = [r for r in rows if STRONG_COPYLEFT.search(r[2])]
    print("# Third-party notices\n")
    print(
        "This project (GPL-3.0, see `LICENSE`) is built on, and ships or installs, the software below.\n"
        "Licence texts are in each project's repository and in the installed packages' `*.dist-info` folders.\n"
    )
    print("## Core engine\n")
    print(
        "- **MarkItDown** by Microsoft Corporation, MIT License: <https://github.com/microsoft/markitdown>. "
        "Used as an unmodified library (pinned in `backend/requirements.txt`). This project is an independent "
        "web front end and API around it and is not affiliated with or endorsed by Microsoft.\n"
    )
    print("## Vendored browser libraries (`frontend/vendor/`)\n")
    print("| Library | Licence |\n|---|---|")
    print("| marked (MarkedJS, Christopher Jeffrey) | MIT |")
    print("| DOMPurify (Cure53 and contributors) | Apache-2.0 or MPL-2.0 (dual) |\n")
    print("## Fonts (`frontend/fonts/`)\n")
    print(
        "Inter (The Inter Project Authors) and Fira Code (The Fira Code Project Authors): SIL Open Font License 1.1.\n"
    )
    print("## Python dependencies (hash-locked)\n")
    print(
        "| Package | Version | Licence (from package metadata) | Included in |\n|---|---|---|---|"
    )
    for name, version, lic, scope in rows:
        print(f"| {name} | {version} | {lic.replace('|', '/')} | {scope} |")
    if copyleft:
        print("\n## Packages with copyleft terms\n")
        for name, version, lic, scope in copyleft:
            print(f"- **{name} {version}**: {lic} ({scope}).")
    print()


if __name__ == "__main__":
    main()
