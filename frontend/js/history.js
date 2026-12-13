/* Conversion history in localStorage, resilient to quota limits. */

const KEY = 'markitdown-history';
const MAX_HISTORY = 20;
const MAX_ENTRY_CHARS = 500000; // larger results are listed but their text is not kept

export function getHistory() {
  try {
    return JSON.parse(localStorage.getItem(KEY) || '[]');
  } catch (_) {
    return [];
  }
}

function write(history) {
  // Drop the oldest entries until the data fits in the browser's quota.
  let dropped = false;
  for (;;) {
    try {
      localStorage.setItem(KEY, JSON.stringify(history));
      return { ok: true, dropped };
    } catch (_) {
      if (history.length <= 1) return { ok: false, dropped };
      history.pop();
      dropped = true;
    }
  }
}

/** Returns {ok, dropped, tooLarge}. */
export function saveToHistory(entry) {
  const record = { ...entry, timestamp: Date.now(), tooLarge: false };
  if (record.markdown && record.markdown.length > MAX_ENTRY_CHARS) {
    record.markdown = null;
    record.tooLarge = true;
  }
  const history = [record, ...getHistory()].slice(0, MAX_HISTORY);
  const result = write(history);
  return { ...result, tooLarge: record.tooLarge };
}

export function clearHistory() {
  localStorage.removeItem(KEY);
}
