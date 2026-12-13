## Ringkasan

<!-- Apa yang berubah dan mengapa. Tautkan isu atau temuan audit (mis. SEC-01) bila ada. -->

## Perubahan

-

## Pengujian

- [ ] `ruff format --check`, `ruff check`, `mypy backend`
- [ ] `pytest tests --cov=backend` (≥ 85%)
- [ ] `pytest tests/e2e -m e2e` bila UI berubah

## Checklist keamanan

- [ ] Input baru (parameter, header, berkas, URL) divalidasi dan dibatasi ukurannya
- [ ] Tidak ada `innerHTML` baru dengan data dinamis tanpa `escapeHtml`/DOMPurify
- [ ] Tidak ada skrip/gaya inline baru (CSP) dan tidak ada sumber pihak ketiga baru
- [ ] Dependensi baru dikunci dengan hash (`scripts/compile_requirements.sh`)
- [ ] Log dan pesan galat tidak memuat isi dokumen, nama berkas, IP, atau header `X-LLM-*`
- [ ] Variabel lingkungan baru didokumentasikan (README / `compose.yaml` / `render.yaml`)
- [ ] `CHANGELOG.md` diperbarui
