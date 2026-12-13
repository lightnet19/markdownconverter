"""Static checks on the frontend: i18n completeness, no third-party scripts, JS syntax."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

FRONTEND = Path(__file__).parent.parent / "frontend"
LANGS = ["en", "id", "ja", "ar", "zh"]


def _i18n_blocks() -> dict[str, str]:
    src = (FRONTEND / "js" / "i18n.js").read_text(encoding="utf-8")
    blocks = {}
    for m in re.finditer(r"^\s{4}'([\w.]+)':\s*\{(.*?)^\s{4}\},?\s*$", src, re.S | re.M):
        blocks[m.group(1)] = m.group(2)
    return blocks


def test_every_i18n_key_has_all_languages():
    blocks = _i18n_blocks()
    assert len(blocks) > 50
    missing = {
        key: [lang for lang in LANGS if not re.search(rf"\b{lang}:\s*['\"`]", body)]
        for key, body in blocks.items()
    }
    missing = {k: v for k, v in missing.items() if v}
    assert not missing, f"keys missing translations: {missing}"


def test_all_referenced_keys_are_defined():
    blocks = _i18n_blocks()
    html = (FRONTEND / "index.html").read_text(encoding="utf-8")
    used = set(re.findall(r'data-i18n(?:-title|-aria-label)?="([\w.]+)"', html))
    for path in (FRONTEND / "js").glob("*.js"):
        if path.name != "i18n.js":
            used |= set(re.findall(r"I18N\.t\('([\w.]+)'\s*[,)]", path.read_text(encoding="utf-8")))
    # keys built dynamically: 'error.' + code
    used |= {
        "error.RATE_LIMITED",
        "error.PAYLOAD_TOO_LARGE",
        "error.NOT_IMPLEMENTED",
        "error.INTERNAL_ERROR",
    }
    undefined = sorted(k for k in used if k not in blocks)
    assert not undefined, f"keys used but not defined: {undefined}"


def test_no_third_party_scripts():
    html = (FRONTEND / "index.html").read_text(encoding="utf-8")
    srcs = re.findall(r'<script[^>]+src="([^"]+)"', html)
    assert srcs
    assert all(s.startswith("/") for s in srcs), srcs


def test_vendored_libraries_match_recorded_hashes():
    import hashlib

    text = (FRONTEND / "vendor" / "VERSIONS.md").read_text(encoding="utf-8")
    for fname in ("marked.umd.js", "purify.min.js"):
        digest = hashlib.sha256((FRONTEND / "vendor" / fname).read_bytes()).hexdigest()
        assert digest in text, f"{fname} differs from the hash recorded in VERSIONS.md"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_js_syntax():
    script = FRONTEND.parent / "scripts" / "check_js.sh"
    result = subprocess.run(["bash", str(script)], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


def test_no_inline_style_attributes_in_markup_or_templates():
    """CSP forbids inline style attributes (style-src has no 'unsafe-inline')."""
    html = (FRONTEND / "index.html").read_text(encoding="utf-8")
    assert not re.search(r"\sstyle=", html)
    for path in (FRONTEND / "js").glob("*.js"):
        assert not re.search(r"style=\\?[\"']", path.read_text(encoding="utf-8")), path.name
