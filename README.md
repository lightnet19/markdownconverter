<div align="center">

# 🚀 Markdown Converter

**Ubah dokumen apa pun menjadi Markdown yang bersih — dalam hitungan detik.**

[![Live Demo](https://img.shields.io/badge/🌐_Live_Demo-markitdown.my.id-7C4DFF?style=for-the-badge)](https://markitdown.my.id)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![CI](https://github.com/lightnet19/markdownconverter/actions/workflows/ci.yml/badge.svg)](https://github.com/lightnet19/markdownconverter/actions/workflows/ci.yml)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://docker.com)
[![License](https://img.shields.io/badge/License-GPL--3.0-blue?style=for-the-badge)](LICENSE)

<br/>

> Dibangun di atas library open-source [**MarkItDown**](https://github.com/microsoft/markitdown) milik Microsoft
> (MIT License), yang menangani 20+ format dokumen. Proyek ini adalah antarmuka web dan API independen di atasnya,
> **tidak berafiliasi dengan dan tidak didukung oleh Microsoft**.

<br/>

![Markdown Converter Banner](frontend/img/og-banner.jpg)

</div>

---

## ✨ Fitur Unggulan

<table>
<tr>
<td width="50%">

### 📂 Konversi Dokumen
- **PDF, DOCX, PPTX, XLSX** → Markdown
- **HTML, CSV, XML, JSON** → Markdown
- **EPUB** (format eBook)
- **JPG, JPEG, PNG** (opsional OCR via LLM Vision)
- **ZIP** (ekstraksi & konversi batch)
- **MSG** (email Outlook)

</td>
<td width="50%">

### ⚡ Produktivitas
- 🔗 **Konversi URL** — tempel URL halaman web mana pun
- 📚 **Batch Convert** — hingga **10 file** sekaligus (50MB/file)
- ✏️ **Live Preview Editor** — split-pane edit Markdown + render HTML
- 📋 **Copy ke Clipboard** — satu klik salin
- 💾 **Download .md** — simpan hasil sebagai file Markdown
- 📦 **Batch Download ZIP** — unduh semua hasil sekaligus
- 🕑 **Riwayat Konversi** — 20 riwayat terakhir tersimpan di lokal

</td>
</tr>
<tr>
<td width="50%">

### 🎨 Tampilan & UX
- 🌙 **Dark / Light Theme** — persisten via `localStorage`
- 🌍 **Multi-bahasa** — 🇺🇸 EN · 🇮🇩 ID · 🇯🇵 JA · 🇸🇦 AR · 🇨🇳 ZH
- 📱 **Fully Mobile-Friendly** — responsif di semua ukuran layar
- 🎭 **Glassmorphic UI** — desain premium modern SaaS
- 🖱️ **Drag & Drop** — unggah file semudah mungkin

</td>
<td width="50%">

### 🔒 Keamanan & Privasi
- 🛡️ **Rate Limiting** — dihitung per file dan per IP (sadar reverse proxy)
- ⏱️ **Timeout Otomatis** — tiap konversi berjalan di proses pekerja yang dihentikan bila melewati batas waktu
- 🧱 **Perlindungan SSRF** — URL ke jaringan internal/privat ditolak; redirect divalidasi ulang
- 🔐 **Tanpa penyimpanan permanen** — file diproses di memori dan tidak disimpan setelah permintaan selesai. Unggahan > ~1 MB dapat ditampung sebentar di berkas sementara yang dihapus saat permintaan selesai. Lihat [halaman privasi](frontend/privacy.html)
- 🔇 **Audio nonaktif secara default** — transkripsi audio mengirim suara ke layanan Google, sehingga hanya aktif jika operator mengatur `ENABLE_AUDIO=true`
- 🤖 **AI-crawler Friendly** — `robots.txt`, `llms.txt`, `ai.txt`, JSON-LD Schema
- 🔍 **SEO Optimal** — meta OG, Twitter Card, sitemap, canonical URL

</td>
</tr>
</table>

---

## 🚀 Quick Start

### Menggunakan Docker (Direkomendasikan)

```bash
# Clone repositori
git clone https://github.com/lightnet19/markdownconverter.git
cd markdownconverter

# Build & jalankan (konfigurasi mirip produksi: filesystem read-only, tanpa bind mount)
docker compose up --build

# Mode pengembangan (bind mount + auto-reload)
# docker compose -f compose.yaml -f compose.dev.yaml up --build

# Buka di browser
open http://localhost:8000
```

### Tanpa Docker (Development)

```bash
# Clone repositori
git clone https://github.com/lightnet19/markdownconverter.git
cd markdownconverter

# Buat virtual environment & install dependensi (terkunci dengan hash; Python 3.12)
python -m venv .venv
source .venv/bin/activate       # macOS/Linux
# .venv\Scripts\activate        # Windows
pip install --require-hashes -r backend/requirements-dev.txt

# Jalankan server
uvicorn backend.app:app --reload --port 8000

# Buka di browser
open http://localhost:8000
```

---

## 🗂️ Struktur Proyek

```
markdownconverter/
├── backend/
│   ├── app.py              # FastAPI app — middleware, /metrics, static mount
│   ├── config.py           # Konfigurasi dari variabel lingkungan
│   ├── deps.py             # Inisialisasi MarkItDown (+ kebijakan audio/OCR)
│   ├── worker.py           # Pool proses pekerja dengan timeout
│   ├── observability.py    # Log JSON, access log, metrik
│   ├── routers/convert.py  # Endpoint konversi
│   ├── security/           # Validasi URL (SSRF), header, batas body, config LLM
│   └── requirements*.in/.txt  # Dependensi (terkunci dengan hash)
├── frontend/
│   ├── index.html          # Halaman utama (SPA)
│   ├── privacy.html        # Kebijakan privasi (EN + ID)
│   ├── css/                # style.css, fonts.css, legal.css
│   ├── fonts/              # Inter & Fira Code (self-hosted, OFL)
│   ├── js/                 # app, api, history, preview, shortcuts, ui, i18n (modul ES)
│   ├── vendor/             # marked & DOMPurify (versi dan hash di VERSIONS.md)
│   ├── .well-known/security.txt
│   ├── img/                # OG banner, favicon, icon
│   ├── robots.txt          # Crawler directives
│   ├── sitemap.xml         # XML sitemap
│   ├── llms.txt            # LLM context file (llms.txt standard)
│   └── ai.txt              # AI crawler permissions
├── tests/                  # Pytest (unit/integrasi) + tests/e2e (Playwright)
├── docs/                   # Dokumentasi pengembangan
├── Dockerfile
├── compose.yaml            # Stack mirip produksi
├── compose.dev.yaml        # Override pengembangan
└── render.yaml             # Blueprint Render
```

---

## 🔌 API Endpoints

| Method | Endpoint | Deskripsi |
|--------|----------|-----------|
| `POST` | `/api/convert/file` | Upload file untuk dikonversi (`multipart/form-data`, field: `files`) |
| `POST` | `/api/convert/url` | Konversi URL ke Markdown (`{"url": "..."}`) |
| `POST` | `/api/convert/download-zip` | Download semua hasil sebagai ZIP (`{"files": [...]}`) |
| `GET` | `/api/health` | Liveness check (`{"status":"ok"}`) |
| `GET` | `/api/info` | Versi, batas ukuran, dan status OCR |
| `GET` | `/metrics` | Metrik Prometheus; 404 kecuali `METRICS_TOKEN` diatur dan dikirim sebagai bearer token |
| `GET` | `/docs` | Swagger UI — hanya jika `EXPOSE_DOCS=true` |
| `GET` | `/robots.txt` | Crawler permission directives |
| `GET` | `/sitemap.xml` | XML sitemap |
| `GET` | `/llms.txt` | LLM-readable context file |
| `GET` | `/ai.txt` | AI crawler permissions |

### Contoh Request

```bash
# Konversi file PDF
curl -X POST http://localhost:8000/api/convert/file \
  -F "files=@document.pdf"

# Konversi URL
curl -X POST http://localhost:8000/api/convert/url \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/article"}'
```

### Format galat per berkas

Hasil yang gagal berisi `error` (teks Inggris, stabil untuk klien API) serta `error_code` dan, bila perlu,
`error_params` (mis. `{"max_mb": 50}`). Frontend menerjemahkan `error_code` ke bahasa yang dipilih; daftar kode ada
di `backend/error_codes.py`. Hasil yang berhasil tidak memuat kedua kunci itu.

---

## 🛠️ Tech Stack

| Layer | Teknologi |
|-------|-----------|
| **Backend** | Python 3.12, FastAPI, Uvicorn |
| **Konversi** | [MarkItDown](https://github.com/microsoft/markitdown) `[all]` — 20+ converter |
| **Frontend** | Vanilla HTML5, CSS3, JavaScript (ES6+) |
| **Markdown Render** | [marked](https://marked.js.org/) + [DOMPurify](https://github.com/cure53/DOMPurify) (di-vendor, bukan CDN) |
| **Styling** | Inter + Fira Code (self-hosted), Glassmorphism CSS |
| **Infrastruktur** | Docker, Docker Compose |
| **Deployment** | Render.com (staging), custom domain `markitdown.my.id` |
| **SEO/AIO** | JSON-LD Schema, Open Graph, Twitter Card, llms.txt |

---

## ☁️ Deployment

| Lingkungan | Host | Cara |
|------------|------|------|
| **Local** | `localhost:8000` | `docker compose up --build` |
| **Staging** | Render.com | Auto-deploy dari GitHub (Docker) |
| **Production** | `markitdown.my.id` | Custom domain via Render |

Render men-deploy branch `main` secara otomatis (`autoDeploy`). Branch lain tidak ikut ter-deploy. Lihat [`render.yaml`](render.yaml) dan [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

### Variabel lingkungan utama

| Variabel | Default | Fungsi |
|---|---|---|
| `ALLOWED_ORIGINS` | `https://markitdown.my.id` | Origin CORS yang diizinkan |
| `TRUSTED_PROXY_HOPS` | `0` | Jumlah reverse proxy tepercaya (Render = 1) |
| `CONVERT_WORKERS` / `CONVERT_TIMEOUT` | `2` / `60` | Proses pekerja (±170 MB RAM per proses) dan batas waktu per file (detik) |
| `MAX_FILE_SIZE` / `MAX_FILES_PER_BATCH` / `MAX_REQUEST_BYTES` | 50 MB / 10 / 60 MB | Batas unggahan |
| `RATE_LIMIT_FILE` / `RATE_LIMIT_FILES` / `RATE_LIMIT_URL` / `RATE_LIMIT_ZIP` / `RATE_LIMIT_WINDOW` | 30 / 60 / 10 / 20 / 60 | Permintaan unggah, jumlah file, permintaan URL, permintaan ZIP per IP per jendela (detik) |
| `CSP_ENFORCE` / `ENABLE_HSTS` | `false` | CSP mode tegak (bukan report-only) dan HSTS |
| `EXPOSE_DOCS` | `false` | Aktifkan `/docs` |
| `ENABLE_AUDIO` | `false` | Aktifkan transkripsi audio (audio dikirim ke Google) |
| `OCR_ENABLED`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL` | — | OCR di sisi server (perlu build `INSTALL_OCR=true`) |
| `LLM_BASE_URL_ALLOWLIST` | OpenAI, DeepSeek, Moonshot, DashScope | Host yang boleh dipakai pengguna sebagai base URL LLM |
| `URL_ALLOWED_PORTS` / `MAX_URL_RESPONSE_BYTES` | 80,443,8080,8443 / 10 MB | Batas konversi URL |
| `LOG_FORMAT` / `LOG_LEVEL` / `METRICS_TOKEN` | `json` / `INFO` / — | Observabilitas |

---

## 🧪 Testing

```bash
# Unit + integrasi (cakupan minimal 85%)
pytest tests/ --cov=backend --cov-report=term-missing

# End-to-end di Chromium (Playwright)
pytest tests/e2e -m e2e

# Tes yang butuh internet
pytest -m network
```

---

## 🌐 SEO & AI Optimization

Markdown Converter dibangun dengan optimasi penuh untuk mesin pencari dan AI:

- **Structured Data** — JSON-LD Schema (`WebApplication`, `FAQPage`, `BreadcrumbList`)
- **Social Preview** — Open Graph & Twitter Card meta tags
- **AI Crawlers** — `robots.txt` mengizinkan `GPTBot`, `ClaudeBot`, `Google-Extended`, `PerplexityBot`, dll.
- **llms.txt** — Mengikuti standar [llms.txt](https://llmstxt.org/) untuk konteks LLM
- **Sitemap** — XML sitemap terindeks di `https://markitdown.my.id/sitemap.xml`

---

## 📄 Lisensi & Atribusi

- **Proyek ini:** GNU General Public License v3.0, lihat [`LICENSE`](LICENSE). Kode sumber: <https://github.com/lightnet19/markdownconverter>.
- **MarkItDown** (Microsoft Corporation, MIT License): dipakai sebagai library yang tidak dimodifikasi dan dikunci ke versi tertentu di `backend/requirements.txt`. Proyek ini dibuat berdasarkan dan di atas MarkItDown, tetapi bukan fork dan bukan produk Microsoft. Nama "MarkItDown" milik pemegang haknya; tampilan dan layanan di sini adalah milik proyek ini.
- **Pihak ketiga lainnya** (dependensi Python, `marked`, DOMPurify, font Inter dan Fira Code): daftar lengkap beserta lisensinya ada di [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md). Berkas itu dibuat dengan `scripts/generate_third_party_notices.py`, dan tes `tests/test_notices.py` gagal bila daftarnya tertinggal dari lock dependensi.
- **Catatan PyMuPDF (build OCR saja):** build dengan `INSTALL_OCR=true` menyertakan PyMuPDF, yang berlisensi AGPL-3.0 atau lisensi komersial Artifex. Image standar (`INSTALL_OCR=false`, default) tidak memuatnya. Bila Anda menjalankan build OCR sebagai layanan jaringan, AGPL mensyaratkan pengguna dapat memperoleh kode sumbernya; tautan "Source" di footer aplikasi dan repositori publik ini dimaksudkan untuk itu. Ini bukan nasihat hukum; konsultasikan bila Anda mendistribusikan atau menyediakan layanan secara komersial.

Proyek ini dilisensikan di bawah **GNU General Public License v3 (GPL v3)** — bebas digunakan, dimodifikasi, dan didistribusikan.

MarkItDown library oleh Microsoft dilisensikan di bawah MIT License terpisah. Lihat [microsoft/markitdown](https://github.com/microsoft/markitdown).

---

<div align="center">

Made with ❤️ by [**alfajri**](https://alfajri.my.id/) &nbsp;·&nbsp; Powered by [MarkItDown](https://github.com/microsoft/markitdown) from Microsoft

</div>
