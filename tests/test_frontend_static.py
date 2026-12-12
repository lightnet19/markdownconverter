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
    js = (FRONTEND / "js" / "app.js").read_text(encoding="utf-8")
    used = set(re.findall(r'data-i18n="([\w.]+)"', html)) | set(
        re.findall(r"I18N\.t\('([\w.]+)'", js)
    )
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
@pytest.mark.parametrize("name", ["app.js", "i18n.js"])
def test_js_syntax(name):
    result = subprocess.run(
        ["node", "--check", str(FRONTEND / "js" / name)], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
