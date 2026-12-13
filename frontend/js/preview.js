/* Markdown preview. Converted documents are untrusted input: always sanitize. */

import { escapeHtml } from './ui.js';

let hookInstalled = false;

function installHooks() {
  if (hookInstalled) return;
  hookInstalled = true;
  DOMPurify.addHook('afterSanitizeAttributes', (node) => {
    if (node.tagName === 'IMG') {
      // Only inline images are rendered. External ones would leak the reader's IP and can track.
      const src = node.getAttribute('src') || '';
      if (!/^(data:image\/|blob:)/i.test(src)) {
        const alt = node.getAttribute('alt') || '';
        node.removeAttribute('src');
        node.setAttribute('alt', '🖼️ ' + I18N.t('preview.blockedImage') + (alt ? ': ' + alt : ''));
        node.classList.add('blocked-image');
      }
    }
    if (node.tagName === 'A') {
      node.setAttribute('target', '_blank');
      node.setAttribute('rel', 'noopener noreferrer');
    }
  });
}

export function renderPreview(target, markdown) {
  try {
    installHooks();
    const html = marked.parse(markdown, { breaks: true });
    target.innerHTML = DOMPurify.sanitize(html, {
      USE_PROFILES: { html: true },
      FORBID_TAGS: [
        'style', 'form', 'input', 'button', 'iframe', 'textarea', 'select',
        'source', 'picture', 'video', 'audio', 'object', 'embed',
      ],
      FORBID_ATTR: ['style', 'srcset', 'sizes', 'poster'],
    });
  } catch (_) {
    target.textContent = I18N.t('preview.error');
  }
}

export function renderError(target, message) {
  target.innerHTML = '<div class="error-message"><p>⚠️ ' + escapeHtml(message) + '</p></div>';
}
