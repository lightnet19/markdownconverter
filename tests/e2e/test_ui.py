import pytest

pytestmark = pytest.mark.e2e


def _upload(page, name, data, mime="text/plain"):
    page.set_input_files("#fileInput", {"name": name, "mimeType": mime, "buffer": data})
    page.click("#convertBtn")


def test_markdown_is_rendered_and_xss_is_neutralised(page):
    dialogs, requests = [], []
    page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
    page.on("request", lambda r: requests.append(r.url))
    _upload(
        page,
        "x.md",
        b"# Title\n\n<img src=x onerror=alert(1)>\n\n<script>alert(2)</script>\n\n"
        b"[c](javascript:alert(3))\n\n**bold**",
        "text/markdown",
    )
    page.wait_for_selector("#editorPreview h1")
    page.wait_for_timeout(500)
    assert dialogs == []
    assert page.locator("#editorPreview [onerror]").count() == 0
    assert page.locator("#editorPreview script").count() == 0
    assert "javascript:" not in page.inner_html("#editorPreview")
    assert not [u for u in requests if "jsdelivr" in u]


def test_no_csp_violations_on_main_flow(page):
    messages = []
    page.on("console", lambda m: messages.append(m.text))
    page.on("pageerror", lambda e: messages.append(str(e)))
    _upload(page, "a.html", b"<h1>Hello</h1>", "text/html")
    page.wait_for_selector("#editorPreview h1")
    bad = [m for m in messages if "Content Security Policy" in m or "Refused" in m]
    assert not bad, bad


def test_docx_conversion_end_to_end(page):
    from pathlib import Path

    data = (Path(__file__).parents[1] / "test_files" / "sample.docx").read_bytes()
    _upload(
        page,
        "sample.docx",
        data,
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    page.wait_for_selector(".result-tab")
    assert page.input_value("#editorTextarea").strip()
    assert "✅" in page.inner_text(".result-tab")


def test_api_key_lives_in_session_storage_by_default(page):
    page.click("#advancedOptionsBtn")
    page.fill("#llmApiKey", "sk-test-12345678")
    assert page.evaluate("sessionStorage.getItem('markitdown-llm-key')") == "sk-test-12345678"
    assert page.evaluate("localStorage.getItem('markitdown-llm-key')") is None

    page.check("#llmRemember")
    assert page.evaluate("localStorage.getItem('markitdown-llm-key')") == "sk-test-12345678"
    assert page.evaluate("sessionStorage.getItem('markitdown-llm-key')") is None

    page.click("#llmClear")
    assert page.evaluate("localStorage.getItem('markitdown-llm-key')") is None
    assert page.input_value("#llmApiKey") == ""


def test_server_validation_error_is_shown_in_toast(page):
    page.click("#advancedOptionsBtn")
    page.fill("#llmApiKey", "sk-test-12345678")
    page.fill("#llmBaseUrl", "http://169.254.169.254/")
    _upload(page, "a.html", b"<h1>x</h1>", "text/html")
    page.wait_for_selector(".toast.error")
    assert "https" in page.inner_text(".toast.error")


def test_unified_error_body_reaches_the_browser(page):
    # The API answers with the unified {error: {code, message}} body that the UI helper parses.
    result = page.evaluate(
        """async () => {
            const body = JSON.stringify({files: []});
            const r = await fetch('/api/convert/download-zip',
              {method: 'POST', headers: {'Content-Type': 'application/json'}, body});
            return {status: r.status, json: await r.json()};
        }"""
    )
    assert result["status"] == 400
    assert result["json"]["error"]["code"] == "BAD_REQUEST"


def test_history_entry_not_duplicated_when_reopened(page):
    _upload(page, "h.html", b"<h1>History</h1>", "text/html")
    page.wait_for_selector("#editorPreview h1")
    page.click("#historyBtn")
    page.wait_for_selector(".history-item[data-index]")
    count_before = page.locator(".history-item[data-index]").count()
    page.click(".history-item[data-index='0']")
    page.click("#historyBtn")
    page.wait_for_selector(".history-item[data-index]")
    assert page.locator(".history-item[data-index]").count() == count_before


# ---------------------------------------------------------------- Phase 4: UX / a11y / i18n


def test_drop_zone_is_keyboard_operable(page):
    # Register the chooser handler first and give Playwright a moment to enable dialog
    # interception; pressing Enter immediately is racy and made this test flaky.
    page.on(
        "filechooser",
        lambda fc: fc.set_files(
            {"name": "k.html", "mimeType": "text/html", "buffer": b"<h1>K</h1>"}
        ),
    )
    page.focus("#dropZone")
    page.wait_for_timeout(300)
    page.keyboard.press("Enter")
    page.wait_for_selector(".file-item", timeout=5000)
    assert "k.html" in page.inner_text(".file-item")


def test_input_tabs_follow_arrow_keys(page):
    page.focus("#tab-upload")
    page.keyboard.press("ArrowRight")
    assert page.get_attribute("#tab-url", "aria-selected") == "true"
    assert page.get_attribute("#tab-upload", "tabindex") == "-1"
    assert page.is_visible("#urlInput")


def test_per_file_error_is_shown_in_the_selected_language(page):
    from pathlib import Path

    data = (Path(__file__).parents[1] / "test_files" / "encrypted_aes256.pdf").read_bytes()
    page.evaluate("localStorage.setItem('markitdown-lang', 'id')")
    page.reload()
    page.wait_for_function("document.documentElement.lang === 'id'")
    _upload(page, "locked.pdf", data, "application/pdf")
    page.wait_for_selector(".error-message")
    text = page.inner_text(".error-message")
    assert "dilindungi kata sandi" in text
    assert "password-protected" not in text
    page.evaluate("localStorage.setItem('markitdown-lang', 'en')")


def test_arabic_switches_to_rtl(page):
    page.evaluate("localStorage.setItem('markitdown-lang', 'ar')")
    page.reload()
    page.wait_for_function("document.documentElement.lang === 'ar'")
    assert page.get_attribute("html", "dir") == "rtl"
    page.evaluate("localStorage.setItem('markitdown-lang', 'en')")
    page.reload()
    page.wait_for_function("document.documentElement.lang === 'en'")
    assert page.get_attribute("html", "dir") in (None, "ltr")


def test_external_images_are_blocked_in_preview(page):
    requests = []
    page.on("request", lambda r: requests.append(r.url))
    _upload(
        page,
        "img.md",
        b"# T\n\n![tracker](https://tracker.invalid/p.png)\n\n<img src='https://tracker2.invalid/x'>",
        "text/markdown",
    )
    page.wait_for_selector("#editorPreview h1")
    page.wait_for_timeout(300)
    assert not [u for u in requests if "tracker" in u]
    assert page.locator("#editorPreview img[src^='http']").count() == 0
    assert page.locator("#editorPreview .blocked-image").count() >= 1


def test_url_result_is_named_and_saved_to_history(page):
    page.route(
        "**/api/convert/url",
        lambda r: r.fulfill(
            status=200,
            content_type="application/json",
            body='{"markdown":"# Remote\\n\\nbody","title":"Remote Page","chars":14}',
        ),
    )
    page.click("#tab-url")
    page.fill("#urlInput", "https://example.com/article")
    page.click("#urlConvertBtn")
    page.wait_for_selector("#editorPreview h1")
    assert "Remote-Page.md" in page.inner_text("#resultTabs")
    stored = page.evaluate("JSON.parse(localStorage.getItem('markitdown-history') || '[]')")
    assert stored and stored[0]["filename"] == "Remote-Page.md"


def test_history_survives_quota_errors(page):
    # Fill localStorage almost completely, then convert: the app must drop old entries instead of
    # throwing, and still show the result.
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.evaluate(
        """() => {
            const filler = 'x'.repeat(200000);
            try { for (let i = 0; i < 60; i++) localStorage.setItem('filler' + i, filler); } catch (_) {}
        }"""
    )
    _upload(page, "q.html", b"<h1>Quota</h1>", "text/html")
    page.wait_for_selector("#editorPreview h1")
    assert errors == []


def test_remove_buttons_disabled_while_converting(page):
    release = []

    def slow(route):
        release.append(route)

    page.route("**/api/convert/file", slow)
    page.set_input_files(
        "#fileInput", {"name": "s.html", "mimeType": "text/html", "buffer": b"<h1>S</h1>"}
    )
    page.click("#convertBtn")
    page.wait_for_function(
        "document.querySelector('.file-remove')?.getAttribute('aria-disabled') === 'true'"
    )
    page.click(".file-remove", force=True)
    assert page.locator(".file-item").count() == 1  # not removed mid-conversion
    for route in release:
        route.abort()


def test_no_serious_axe_violations(page):
    axe_mod = pytest.importorskip("axe_playwright_python.sync_playwright")
    _upload(page, "a.html", b"<h1>Hi</h1><p>text</p>", "text/html")
    page.wait_for_selector("#editorPreview h1")
    page.wait_for_timeout(1500)  # let the results fade-in finish; avoids transient contrast reads
    result = axe_mod.Axe().run(page)
    bad = [
        (v["id"], v["impact"])
        for v in result.response["violations"]
        if v["impact"] in ("serious", "critical")
    ]
    assert not bad, bad


def test_privacy_page_is_accessible_and_self_contained(page, base_url):
    axe_mod = pytest.importorskip("axe_playwright_python.sync_playwright")
    requests = []
    page.on("request", lambda r: requests.append(r.url))
    page.goto(f"{base_url}/privacy.html")
    page.wait_for_selector("h1")
    page.wait_for_timeout(500)
    assert [u for u in requests if not u.startswith(base_url)] == []
    bad = [
        v["id"]
        for v in axe_mod.Axe().run(page).response["violations"]
        if v["impact"] in ("serious", "critical")
    ]
    assert not bad, bad
    page.goto(base_url)
    page.click("a[href='/privacy.html']")
    page.wait_for_url("**/privacy.html")
