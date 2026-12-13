/* Server communication helpers: limits, error messages, LLM headers. */

export const limits = {
  maxFileSize: 50 * 1024 * 1024,
  maxFiles: 10,
  maxRequestBytes: 60 * 1024 * 1024,
};

/** Fetches /api/info once; updates `limits` and returns the payload (or null on failure). */
export async function loadServerInfo() {
  try {
    const data = await (await fetch('/api/info')).json();
    if (data.limits) {
      limits.maxFileSize = data.limits.max_file_size || limits.maxFileSize;
      limits.maxFiles = data.limits.max_files_per_batch || limits.maxFiles;
      limits.maxRequestBytes = data.limits.max_request_bytes || limits.maxRequestBytes;
    }
    return data;
  } catch (_) {
    return null;
  }
}

// Error codes whose generic text we translate; others keep the server's specific message
// (e.g. "LLM base URL must use https").
const TRANSLATED_CODES = ['RATE_LIMITED', 'PAYLOAD_TOO_LARGE', 'NOT_IMPLEMENTED', 'INTERNAL_ERROR'];

/** Understands {error:{code,message}}, {error:"..."} and {detail:"..."} bodies. */
export function errorMessage(body, fallback) {
  if (!body) return fallback;
  const err = body.error;
  if (err && typeof err === 'object') {
    if (TRANSLATED_CODES.includes(err.code)) return I18N.t('error.' + err.code);
    if (err.message) return err.message;
  }
  if (typeof err === 'string') return err;
  if (typeof body.detail === 'string') return body.detail;
  return fallback;
}

/** Headers carrying the user's own LLM settings (only when a key is set). */
export function llmHeaders({ apiKey, baseUrl, model }) {
  const headers = {};
  if (!apiKey) return headers;
  headers['X-LLM-API-Key'] = apiKey;
  if (baseUrl) headers['X-LLM-Base-URL'] = baseUrl;
  if (model) headers['X-LLM-Model'] = model;
  return headers;
}

/** A readable file name for a URL result: page title, else host + path. */
export function nameForUrlResult(result, url) {
  let base = (result.title || '').trim();
  if (!base) {
    try {
      const u = new URL(url);
      base = u.hostname + (u.pathname !== '/' ? u.pathname : '');
    } catch (_) {
      base = 'page';
    }
  }
  base = base.replace(/[^\p{L}\p{N}._-]+/gu, '-').replace(/^-+|-+$/g, '').slice(0, 80);
  return (base || 'page') + '.md';
}
