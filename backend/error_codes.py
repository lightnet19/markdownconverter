"""Stable codes for per-file/URL conversion errors.

Each code has a translated message in `frontend/js/i18n.js` (`ferr.<CODE>`); a test keeps the two
lists identical. The English `error` text stays in every result for API clients.
"""

FILE_ERROR_CODES = frozenset(
    {
        "FILE_TOO_LARGE",
        "TIMEOUT",
        "WORKER_CRASHED",
        "UNSUPPORTED_FORMAT",
        "AUDIO_DISABLED",
        "RESOURCE_LIMIT",
        "PDF_PASSWORD",
        "PDF_FAILED",
        "CONVERSION_FAILED",
        "URL_UNRESOLVED",
        "URL_NON_PUBLIC",
        "URL_INVALID",
        "URL_SCHEME",
        "URL_CREDENTIALS",
        "URL_PORT",
        "URL_BLOCKED",
        "URL_TOO_LARGE",
        "URL_FAILED",
    }
)
