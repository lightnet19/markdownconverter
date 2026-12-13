/* ===================================================================
   Markdown Converter — Frontend Application (ES module)
   =================================================================== */

import { $, $$, escapeHtml, showToast, showTopLoader, hideTopLoader, makeRovingTabs, selectTab } from './ui.js';
import {
  limits, loadServerInfo, errorMessage, resultErrorText, llmHeaders, nameForUrlResult,
} from './api.js';
import { getHistory, saveToHistory, clearHistory } from './history.js';
import { renderPreview, renderError } from './preview.js';
import { initShortcuts, modLabel } from './shortcuts.js';

const state = {
  files: [],
  submitted: [], // uids of the files in the batch currently/last converted (index = result index)
  results: [],
  activeResultIdx: 0,
  isConverting: false,
};
let nextFileUid = 1;

const dropZone = $('#dropZone');
const fileInput = $('#fileInput');
const fileList = $('#fileList');
const convertBtn = $('#convertBtn');
const urlInput = $('#urlInput');
const urlConvertBtn = $('#urlConvertBtn');
const urlStatus = $('#urlStatus');
const loadingOverlay = $('#loadingOverlay');
const loadingText = $('#loadingText');
const progressContainer = $('#progressContainer');
const progressFill = $('#progressFill');
const progressText = $('#progressText');
const resultsSection = $('#resultsSection');
const resultTabs = $('#resultTabs');
const editorTextarea = $('#editorTextarea');
const editorPreview = $('#editorPreview');
const copyBtn = $('#copyBtn');
const downloadBtn = $('#downloadBtn');
const wordWrapToggle = $('#wordWrapToggle');
const clearBtn = $('#clearBtn');
const themeToggle = $('#themeToggle');
const historyBtn = $('#historyBtn');
const historyPanel = $('#historyPanel');
const historyList = $('#historyList');
const historyClearBtn = $('#historyClearBtn');
const downloadAllBtn = $('#downloadAllBtn');
const editorStats = $('#editorStats');
const appContainer = $('.app-container');

// ---- Busy state (announced to assistive tech) ----
function setBusy(busy) {
  state.isConverting = busy;
  appContainer.setAttribute('aria-busy', busy ? 'true' : 'false');
  $$('.file-remove').forEach((b) => b.setAttribute('aria-disabled', busy ? 'true' : 'false'));
}

// ---- Server info: limits + OCR badge ----
loadServerInfo().then((info) => {
  if (info && info.ocr && info.ocr.server_enabled) {
    const badge = $('#ocrBadge');
    badge.hidden = false;
    badge.title = I18N.t('ocr.badge');
  }
});

// ---- Advanced Options / LLM settings ----
const advancedOptionsBtn = $('#advancedOptionsBtn');
const advancedOptionsContent = $('#advancedOptionsContent');
const llmApiKey = $('#llmApiKey');
const llmBaseUrl = $('#llmBaseUrl');
const llmModel = $('#llmModel');
const llmRemember = $('#llmRemember');
const llmClear = $('#llmClear');
const KEY_NAME = 'markitdown-llm-key';

advancedOptionsBtn.addEventListener('click', () => {
  const isExpanded = advancedOptionsBtn.getAttribute('aria-expanded') === 'true';
  advancedOptionsBtn.setAttribute('aria-expanded', String(!isExpanded));
  advancedOptionsContent.hidden = isExpanded;
});

function currentLlm() {
  return {
    apiKey: llmApiKey.value.trim(),
    baseUrl: llmBaseUrl.value.trim(),
    model: llmModel.value.trim(),
  };
}

// The API key lives in sessionStorage by default; localStorage only when the user opts in.
function initLlmSettings() {
  const legacy = localStorage.getItem(KEY_NAME);
  const remembered = localStorage.getItem('markitdown-llm-remember') === 'true';
  if (legacy && !remembered) {
    sessionStorage.setItem(KEY_NAME, legacy);
    localStorage.removeItem(KEY_NAME);
  }
  llmRemember.checked = remembered;
  llmApiKey.value = (remembered ? localStorage.getItem(KEY_NAME) : sessionStorage.getItem(KEY_NAME)) || '';
  llmBaseUrl.value = localStorage.getItem('markitdown-llm-base') || '';
  llmModel.value = localStorage.getItem('markitdown-llm-model') || 'gpt-4o';

  const save = () => {
    const key = llmApiKey.value.trim();
    localStorage.setItem('markitdown-llm-remember', llmRemember.checked ? 'true' : 'false');
    if (llmRemember.checked) {
      localStorage.setItem(KEY_NAME, key);
      sessionStorage.removeItem(KEY_NAME);
    } else {
      sessionStorage.setItem(KEY_NAME, key);
      localStorage.removeItem(KEY_NAME);
    }
    localStorage.setItem('markitdown-llm-base', llmBaseUrl.value.trim());
    localStorage.setItem('markitdown-llm-model', llmModel.value.trim() || 'gpt-4o');
  };
  [llmApiKey, llmBaseUrl, llmModel].forEach((el) => el.addEventListener('input', save));
  llmRemember.addEventListener('change', save);
  llmClear.addEventListener('click', () => {
    llmApiKey.value = '';
    localStorage.removeItem(KEY_NAME);
    sessionStorage.removeItem(KEY_NAME);
    showToast(I18N.t('toast.keyCleared'), 'info');
  });
}
initLlmSettings();

// ---- i18n (also sets <html lang> and dir) ----
const langSelector = $('#langSelector');
langSelector.value = I18N.current;
langSelector.addEventListener('change', () => {
  I18N.lang = langSelector.value;
});
I18N.apply();

// ---- Theme ----
function themeName(theme) {
  return I18N.t(theme === 'dark' ? 'theme.dark' : 'theme.light');
}
function initTheme() {
  const saved = localStorage.getItem('markitdown-theme') || 'dark';
  document.documentElement.setAttribute('data-theme', saved);
  themeToggle.textContent = saved === 'dark' ? '🌙' : '☀️';
}
initTheme();
themeToggle.addEventListener('click', () => {
  const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('markitdown-theme', next);
  themeToggle.textContent = next === 'dark' ? '🌙' : '☀️';
  showToast(I18N.t('toast.themeSwitch', { theme: themeName(next) }), 'info');
});

// ---- History ----
function historyNameFor(r, i) {
  return r.filename || 'result ' + (i + 1);
}

function renderHistory() {
  const history = getHistory();
  historyList.textContent = '';
  if (history.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'history-item history-empty';
    empty.textContent = I18N.t('history.empty');
    historyList.appendChild(empty);
    return;
  }
  history.forEach((item, i) => {
    const row = document.createElement('div');
    row.className = 'history-item';
    row.dataset.index = String(i);
    row.tabIndex = 0;
    row.setAttribute('role', 'button');
    const time = new Date(item.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    row.innerHTML =
      '<span class="history-item-icon">' + (item.error ? '❌' : '✅') + '</span>' +
      '<span class="history-item-name">' + escapeHtml(item.filename || 'result ' + (i + 1)) + '</span>' +
      '<span class="history-item-time">' + escapeHtml(time) + '</span>';
    const open = () => openHistoryEntry(i);
    row.addEventListener('click', open);
    row.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        open();
      }
    });
    historyList.appendChild(row);
  });
}

function openHistoryEntry(index) {
  const entry = getHistory()[index];
  if (!entry) return;
  state.results = [entry];
  state.submitted = [];
  state.activeResultIdx = 0;
  renderResults(false); // re-opening must not create a duplicate entry
  toggleHistory(false);
  if (entry.tooLarge) showToast(I18N.t('history.tooLarge'), 'info');
}

function toggleHistory(show) {
  historyPanel.hidden = !show;
  historyBtn.setAttribute('aria-expanded', String(show));
  if (show) renderHistory();
}

historyBtn.addEventListener('click', () => toggleHistory(historyPanel.hidden));
historyClearBtn.addEventListener('click', () => {
  clearHistory();
  renderHistory();
  showToast(I18N.t('toast.historyCleared'), 'info');
});

// ---- Input tabs (File / URL) ----
const inputTabs = Array.from($$('.input-tab'));
function activateInputTab(tab) {
  selectTab(inputTabs, tab);
  $$('.input-panel').forEach((p) => p.classList.remove('active'));
  document.getElementById('panel-' + tab.dataset.tab).classList.add('active');
}
inputTabs.forEach((tab) => tab.addEventListener('click', () => activateInputTab(tab)));
makeRovingTabs(inputTabs, activateInputTab);

// ---- Drag & drop / keyboard-accessible drop zone ----
dropZone.addEventListener('click', () => fileInput.click());
dropZone.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' || e.key === ' ') {
    e.preventDefault();
    fileInput.click();
  }
});
dropZone.addEventListener('dragover', (e) => {
  e.preventDefault();
  dropZone.classList.add('drag-over');
});
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
dropZone.addEventListener('drop', (e) => {
  e.preventDefault();
  dropZone.classList.remove('drag-over');
  if (e.dataTransfer.files.length) handleFiles(Array.from(e.dataTransfer.files));
});
fileInput.addEventListener('change', () => {
  if (fileInput.files.length) handleFiles(Array.from(fileInput.files));
  fileInput.value = '';
});

// ---- File validation ----
function handleFiles(fileArray) {
  if (state.isConverting) return;
  const errors = [];
  const valid = [];

  if (fileArray.length > limits.maxFiles) {
    showToast(I18N.t('toast.maxFiles', { max: limits.maxFiles }), 'error');
    return;
  }
  for (const f of fileArray) {
    if (f.size > limits.maxFileSize) errors.push(I18N.t('toast.fileTooLarge', { name: f.name }));
    else if (f.size === 0) errors.push(I18N.t('toast.fileEmpty', { name: f.name }));
    else valid.push(f);
  }
  if (errors.length) showToast(errors.join('\n'), 'error');
  if (!valid.length) return;

  const total = valid.reduce((sum, f) => sum + f.size, 0);
  if (total > limits.maxRequestBytes * 0.95) {
    showToast(I18N.t('toast.requestTooLarge', { max: Math.floor(limits.maxRequestBytes / (1024 * 1024)) }), 'error');
    return;
  }

  valid.forEach((f) => { f._uid = nextFileUid++; });
  state.files = valid;
  state.submitted = [];
  state.results = [];
  state.activeResultIdx = 0;
  renderFileList();
  convertBtn.hidden = false;
  resultsSection.classList.remove('visible', 'show');
}

const FILE_ICONS = {
  pdf: '📕', docx: '📘', doc: '📘', pptx: '📙', ppt: '📙',
  xlsx: '📗', xls: '📗', csv: '📊', html: '🌐', htm: '🌐',
  json: '📋', xml: '📋', md: '📝', txt: '📄', epub: '📖',
  zip: '📦', rar: '📦', gz: '📦',
  jpg: '🖼️', jpeg: '🖼️', png: '🖼️', gif: '🖼️', svg: '🖼️',
  wav: '🎵', mp3: '🎵', ogg: '🎵',
  msg: '✉️', rss: '📡',
};
const fileIcon = (name) => FILE_ICONS[name.split('.').pop().toLowerCase()] || '📄';

function renderFileList() {
  fileList.hidden = false;
  fileList.innerHTML = state.files.map((f) => {
    const size = f.size > 1024 * 1024
      ? (f.size / (1024 * 1024)).toFixed(1) + ' MB'
      : (f.size / 1024).toFixed(0) + ' KB';
    const ext = f.name.split('.').pop().toUpperCase() || '?';
    return (
      '<div class="file-item" data-file-id="' + f._uid + '">' +
        '<span class="file-icon">' + fileIcon(f.name) + '</span>' +
        '<span class="file-name">' + escapeHtml(f.name) + '</span>' +
        '<span class="file-size">' + size + '</span>' +
        '<span class="file-ext">' + escapeHtml(ext) + '</span>' +
        '<span class="file-status pending">' + I18N.t('file.status.pending') + '</span>' +
        '<button type="button" class="file-remove" aria-disabled="false">✕</button>' +
      '</div>'
    );
  }).join('');
  refreshRemoveLabels();

  fileList.querySelectorAll('.file-item').forEach((item) => {
    const uid = Number(item.dataset.fileId);
    item.querySelector('.file-remove').addEventListener('click', (e) => {
      e.stopPropagation();
      if (state.isConverting || item.classList.contains('removing')) return;
      item.classList.add('removing');
      item.addEventListener('animationend', () => removeFile(uid, item), { once: true });
      // Reduced-motion users get no animation, so remove without waiting for it.
      if (getComputedStyle(item).animationName === 'none') removeFile(uid, item);
    });
  });
}

function removeFile(uid, item) {
  const idx = state.files.findIndex((f) => f._uid === uid);
  if (idx !== -1) state.files.splice(idx, 1);
  item.remove();
  if (state.files.length === 0) {
    state.results = [];
    state.submitted = [];
    state.activeResultIdx = 0;
    fileList.hidden = true;
    convertBtn.hidden = true;
    resultsSection.classList.remove('visible', 'show');
  }
}

function refreshRemoveLabels() {
  $$('.file-remove').forEach((b) => {
    const label = I18N.t('file.remove');
    b.title = label;
    b.setAttribute('aria-label', label);
  });
}

// ---- Convert files (XHR for upload progress) ----
function finishConversion() {
  setBusy(false);
  convertBtn.disabled = false;
  convertBtn.textContent = I18N.t('btn.convertAll');
  loadingOverlay.hidden = true;
  progressContainer.hidden = true;
  hideTopLoader();
}

convertBtn.addEventListener('click', () => {
  if (state.isConverting) return;
  setBusy(true);
  convertBtn.disabled = true;
  convertBtn.textContent = I18N.t('btn.converting');
  loadingOverlay.hidden = false;
  loadingText.textContent = I18N.t('loading.uploading');
  progressContainer.hidden = false;
  progressFill.style.width = '0%';
  progressText.textContent = I18N.t('file.count', { count: 0, max: state.files.length });
  showTopLoader();

  state.submitted = state.files.map((f) => f._uid);
  const formData = new FormData();
  state.files.forEach((f) => formData.append('files', f));
  state.submitted.forEach((uid) => {
    const status = fileList.querySelector('[data-file-id="' + uid + '"] .file-status');
    if (status) {
      status.className = 'file-status converting';
      status.textContent = I18N.t('file.status.converting');
    }
  });

  const xhr = new XMLHttpRequest();
  xhr.open('POST', '/api/convert/file');
  const headers = llmHeaders(currentLlm());
  Object.keys(headers).forEach((h) => xhr.setRequestHeader(h, headers[h]));

  xhr.upload.onprogress = (e) => {
    if (e.lengthComputable) progressFill.style.width = Math.round((e.loaded / e.total) * 100) + '%';
  };

  xhr.onload = () => {
    progressFill.style.width = '100%';
    progressText.textContent = I18N.t('file.count', { count: state.files.length, max: state.files.length });
    loadingText.textContent = I18N.t('loading.processing');

    let body = null;
    try { body = JSON.parse(xhr.responseText); } catch (_) { /* handled below */ }

    if (xhr.status >= 200 && xhr.status < 300 && Array.isArray(body)) {
      state.results = body;
      renderResults();
    } else if (xhr.status >= 200 && xhr.status < 300) {
      showToast(I18N.t('toast.invalidResponse'), 'error');
    } else {
      showToast(errorMessage(body, I18N.t('toast.serverError', { status: xhr.status })), 'error');
      state.submitted.forEach((uid) => {
        const status = fileList.querySelector('[data-file-id="' + uid + '"] .file-status');
        if (status) {
          status.className = 'file-status error';
          status.textContent = I18N.t('file.status.error');
        }
      });
    }
    finishConversion();
  };

  xhr.onerror = () => {
    showToast(I18N.t('toast.networkError'), 'error');
    finishConversion();
  };

  xhr.send(formData);
});

// ---- Convert URL ----
urlConvertBtn.addEventListener('click', async () => {
  const url = urlInput.value.trim();
  if (!url) { showToast(I18N.t('toast.enterUrl'), 'error'); return; }

  urlConvertBtn.disabled = true;
  urlConvertBtn.textContent = I18N.t('btn.converting');
  urlStatus.hidden = false;
  urlStatus.innerHTML = '<div class="url-progress"><span class="spinner-small"></span> ' + I18N.t('url.fetching') + '</div>';
  showTopLoader();
  setBusy(true);

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 60000);
  try {
    const resp = await fetch('/api/convert/url', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...llmHeaders(currentLlm()) },
      body: JSON.stringify({ url }),
      signal: controller.signal,
    });
    const result = await resp.json().catch(() => null);
    if (!resp.ok || !result || result.error) {
      throw new Error(
        result && typeof result.error === 'string'
          ? resultErrorText(result)
          : errorMessage(result, 'Conversion failed'),
      );
    }

    result.filename = nameForUrlResult(result, url);
    state.results = [result];
    state.submitted = [];
    state.activeResultIdx = 0;
    renderResults();
    urlStatus.textContent = I18N.t('url.success');
    setTimeout(() => { urlStatus.hidden = true; }, 3000);
  } catch (err) {
    const msg = err.name === 'AbortError' ? I18N.t('url.timeout') : err.message;
    showToast(msg, 'error');
    urlStatus.textContent = '❌ ' + msg;
  } finally {
    clearTimeout(timeoutId);
    setBusy(false);
    urlConvertBtn.disabled = false;
    urlConvertBtn.textContent = I18N.t('btn.convert');
    hideTopLoader();
  }
});

// ---- Results ----
function saveResultsToHistory() {
  let dropped = false;
  let failed = false;
  state.results.forEach((r) => {
    if (r.filename && r.markdown) {
      const res = saveToHistory({
        filename: r.filename,
        markdown: r.markdown,
        title: r.title || null,
        error: r.error || null,
        source: r.url ? 'url' : 'file',
        url: r.url || null,
      });
      dropped = dropped || res.dropped;
      failed = failed || !res.ok;
    }
  });
  if (dropped || failed) showToast(I18N.t('history.quotaFull'), 'info');
}

// `save` is false when re-opening an entry from history.
function renderResults(save) {
  resultsSection.classList.add('show');
  resultsSection.offsetHeight; // force layout so the transition runs
  resultsSection.classList.add('visible');
  renderResultTabs();
  showResult(0);
  updateFileStatuses();
  if (save !== false) saveResultsToHistory();
  downloadAllBtn.hidden = state.results.length < 2;
}

let resultTabEls = [];
function activateResultTab(tab) {
  selectTab(resultTabEls, tab);
  showResult(Number(tab.dataset.index));
}

function renderResultTabs() {
  resultTabs.innerHTML = state.results.map((r, i) =>
    '<button type="button" class="result-tab' + (i === 0 ? ' active' : '') + '" role="tab" data-index="' + i +
    '" aria-selected="' + (i === 0) + '" tabindex="' + (i === 0 ? 0 : -1) + '">' +
      '<span class="tab-check">' + (r.error ? '❌' : '✅') + '</span> ' + escapeHtml(historyNameFor(r, i)) +
    '</button>'
  ).join('');
  resultTabEls = Array.from(resultTabs.querySelectorAll('.result-tab'));
  resultTabEls.forEach((tab) => tab.addEventListener('click', () => activateResultTab(tab)));
  makeRovingTabs(resultTabEls, activateResultTab);
}

function showResult(idx) {
  state.activeResultIdx = idx;
  const r = state.results[idx];
  if (!r) return;
  if (r.error) {
    editorTextarea.value = '';
    renderError(editorPreview, resultErrorText(r));
  } else {
    editorTextarea.value = r.markdown || '';
    renderPreview(editorPreview, r.markdown || '');
  }
  updateEditorStats();
}

function updateFileStatuses() {
  state.results.forEach((r, i) => {
    const uid = state.submitted[i];
    const status = uid !== undefined && fileList.querySelector('[data-file-id="' + uid + '"] .file-status');
    if (!status) return;
    status.className = 'file-status ' + (r.error ? 'error' : 'done');
    status.textContent = I18N.t(r.error ? 'file.status.error' : 'file.status.done');
  });
}

// ---- Editor ----
editorTextarea.addEventListener('input', () => {
  renderPreview(editorPreview, editorTextarea.value);
  updateEditorStats();
});

function updateEditorStats() {
  const text = editorTextarea.value || '';
  const trimmed = text.trim();
  editorStats.textContent = I18N.t('editor.stats', {
    chars: text.length.toLocaleString(),
    words: (trimmed ? trimmed.split(/\s+/).length : 0).toLocaleString(),
    lines: (text ? text.split('\n').length : 0).toLocaleString(),
  });
}

wordWrapToggle.addEventListener('change', () => {
  editorTextarea.classList.toggle('word-wrap', wordWrapToggle.checked);
});
if (wordWrapToggle.checked) editorTextarea.classList.add('word-wrap');

// ---- Downloads / copy / clear ----
function triggerDownload(blob, name) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  URL.revokeObjectURL(a.href);
}

downloadAllBtn.addEventListener('click', async () => {
  const files = state.results
    .filter((r) => !r.error && r.markdown)
    .map((r) => ({ filename: r.filename || 'result.md', markdown: r.markdown }));
  if (files.length === 0) { showToast(I18N.t('loading.noResults'), 'error'); return; }
  try {
    const resp = await fetch('/api/convert/download-zip', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ files }),
    });
    if (!resp.ok) throw new Error(errorMessage(await resp.json().catch(() => null), 'Server error'));
    triggerDownload(await resp.blob(), 'converted_files.zip');
    showToast(I18N.t('toast.downloadedZip', { count: files.length }), 'success');
  } catch (err) {
    showToast(err.message && err.message !== 'Server error' ? err.message : I18N.t('toast.downloadZipFail'), 'error');
  }
});

clearBtn.addEventListener('click', () => {
  state.files = [];
  state.submitted = [];
  state.results = [];
  state.activeResultIdx = 0;
  setBusy(false);
  fileList.hidden = true;
  fileList.innerHTML = '';
  convertBtn.hidden = true;
  convertBtn.disabled = false;
  convertBtn.textContent = I18N.t('btn.convertAll');
  resultsSection.classList.remove('visible', 'show');
  editorTextarea.value = '';
  editorPreview.innerHTML = '';
  updateEditorStats();
  urlInput.value = '';
  urlStatus.hidden = true;
  progressContainer.hidden = true;
  loadingOverlay.hidden = true;
  downloadAllBtn.hidden = true;
  toggleHistory(false);
  showToast(I18N.t('toast.cleared'), 'info');
});

async function copyCurrent() {
  const text = editorTextarea.value;
  if (!text) { showToast(I18N.t('toast.nothingToCopy'), 'info'); return false; }
  try {
    await navigator.clipboard.writeText(text);
    showToast(I18N.t('toast.copied'), 'success');
  } catch (_) {
    showToast(I18N.t('toast.copyFail'), 'error');
  }
  return true;
}
copyBtn.addEventListener('click', copyCurrent);

function downloadCurrent() {
  const text = editorTextarea.value;
  if (!text) { showToast(I18N.t('toast.nothingToDownload'), 'info'); return false; }
  const r = state.results[state.activeResultIdx];
  const name = (r && r.filename ? r.filename : 'converted').replace(/\.[^.]+$/, '') + '.md';
  triggerDownload(new Blob([text], { type: 'text/markdown' }), name);
  showToast(I18N.t('toast.downloaded', { name }), 'success');
  return true;
}
downloadBtn.addEventListener('click', downloadCurrent);

// ---- Shortcuts and labels that depend on language ----
function refreshLocalizedLabels() {
  const mod = modLabel();
  copyBtn.title = I18N.t('toolbar.copy') + ' (Alt+Shift+C)';
  downloadBtn.title = I18N.t('toolbar.download') + ' (Alt+Shift+D)';
  convertBtn.title = mod + '+Enter';
  refreshRemoveLabels();
  updateEditorStats();
  const theme = document.documentElement.getAttribute('data-theme');
  themeToggle.title = I18N.t('theme.toggle') + ' (' + themeName(theme) + ')';
  if (!state.isConverting) convertBtn.textContent = I18N.t('btn.convertAll');
}
document.addEventListener('i18n-updated', refreshLocalizedLabels);
refreshLocalizedLabels();

initShortcuts({
  convert() {
    const urlActive = $('.input-tab.active').dataset.tab === 'url';
    const btn = urlActive ? urlConvertBtn : convertBtn;
    if (btn.hidden || btn.disabled) return false;
    btn.click();
    return true;
  },
  copy() { copyCurrent(); return !!editorTextarea.value; },
  download() { return downloadCurrent(); },
  escape() { if (!historyPanel.hidden) toggleHistory(false); },
  hint() { showToast(I18N.t('toast.shortcutHint'), 'info'); },
});

updateEditorStats();
