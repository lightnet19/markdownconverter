# Vendored frontend libraries

Served from our own origin (no CDN) so the CSP can use `script-src 'self'`.
Update by running `npm pack <pkg>@<version>` and copying the files below; then update this table.

| Library | Version | File | SHA-256 |
|---|---|---|---|
| marked | 18.4.1 | `marked.umd.js` (npm: `lib/marked.umd.js`) | 37cbf86d5a315ddec5bfdbe48e4faa381d58f15bd1fc8d2b304d7dd72adff6bb |
| DOMPurify | 3.5.1 | `purify.min.js` (npm: `dist/purify.min.js`) | a13be6d8a4a810f42894a3112b219d642e403146100afee22d923a0ae9476d64 |
