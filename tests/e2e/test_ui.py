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
