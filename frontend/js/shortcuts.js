/* Keyboard shortcuts. Alt+Shift+C/D avoid browser/devtools conflicts (Ctrl+Shift+C inspects). */

const STORAGE_KEY = 'markitdown-shortcut-toast-shown';

export function isMac() {
  const platform = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || '';
  return platform.toUpperCase().includes('MAC');
}

export function modLabel() {
  return isMac() ? '⌘' : 'Ctrl';
}

/**
 * handlers: { convert(), copy(), download(), escape(), hint() }
 * Each returns true when it actually did something (used to show the one-time hint).
 */
export function initShortcuts(handlers) {
  let hintShown = localStorage.getItem(STORAGE_KEY) === 'true';

  document.addEventListener('keydown', (e) => {
    const mod = isMac() ? e.metaKey : e.ctrlKey;
    let triggered = false;

    if (mod && e.key === 'Enter') {
      e.preventDefault();
      triggered = handlers.convert();
    } else if (e.altKey && e.shiftKey && e.code === 'KeyC') {
      e.preventDefault();
      triggered = handlers.copy();
    } else if (e.altKey && e.shiftKey && e.code === 'KeyD') {
      e.preventDefault();
      triggered = handlers.download();
    } else if (e.key === 'Escape') {
      handlers.escape();
    }

    if (triggered && !hintShown) {
      hintShown = true;
      localStorage.setItem(STORAGE_KEY, 'true');
      handlers.hint();
    }
  });
}
