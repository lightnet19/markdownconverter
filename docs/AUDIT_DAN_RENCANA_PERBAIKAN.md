# Laporan Audit & Rencana Perbaikan — Markdown Converter

| Atribut | Nilai |
|---|---|
| Repositori | `lightnet19/markdownconverter` |
| Commit yang diaudit | `f41ab9f` (fix: add missing i18n translation keys for advanced options) |
| Tanggal audit | 12 Desember 2026 |
| Lingkup | Backend (FastAPI), frontend (HTML/CSS/JS vanilla), tes, CI, Docker/Render, dokumentasi, aset SEO |
| Versi dependensi saat pengujian | `markitdown 0.1.10`, `fastapi 0.168.0`, `starlette 1.10.0`, `pdfminer.six 20260107`, `ruff 0.17.7`, `mypy 2.4.1`, `pytest 9.2.0` (hasil `pip install -r backend/requirements-dev.txt` tanpa pin) |
| Status dokumen | Fase 0–5 diimplementasikan di PR #1 (pengecualian dan penyesuaian ada di deskripsi PR); F0-07 (deploy, rotasi secret, pemeriksaan log) menunggu tindakan pemilik; sisa Fase 5 (branch protection, secret scanning, digest image, Trivy/gitleaks) ada di `docs/ROADMAP.md` |

---

## Daftar Isi

1. [Ringkasan Eksekutif](#1-ringkasan-eksekutif)
2. [Metodologi Audit](#2-metodologi-audit)
3. [Gambaran Sistem Saat Ini](#3-gambaran-sistem-saat-ini)
4. [Skala Keparahan](#4-skala-keparahan)
5. [Temuan Audit](#5-temuan-audit)
   - 5.1 [Keamanan (SEC)](#51-keamanan-sec)
   - 5.2 [Kinerja & Keandalan (REL)](#52-kinerja--keandalan-rel)
   - 5.3 [Kualitas Kode & CI (QA)](#53-kualitas-kode--ci-qa)
   - 5.4 [Pengujian (TEST)](#54-pengujian-test)
   - 5.5 [Frontend, UX & Aksesibilitas (FE)](#55-frontend-ux--aksesibilitas-fe)
   - 5.6 [Infrastruktur & Deployment (OPS)](#56-infrastruktur--deployment-ops)
   - 5.7 [Dokumentasi, Klaim Privasi & Aset (DOC)](#57-dokumentasi-klaim-privasi--aset-doc)
6. [Rencana Perbaikan Bertahap](#6-rencana-perbaikan-bertahap)
   - Fase 0 — [Hotfix darurat (≤ 24 jam)](#fase-0--hotfix-darurat--24-jam)
   - Fase 1 — [Pengerasan keamanan](#fase-1--pengerasan-keamanan)
   - Fase 2 — [Kinerja & keandalan](#fase-2--kinerja--keandalan)
   - Fase 3 — [Pengujian & CI/CD](#fase-3--pengujian--cicd)
   - Fase 4 — [Frontend, UX & aksesibilitas](#fase-4--frontend-ux--aksesibilitas)
   - Fase 5 — [Infrastruktur, dokumentasi & tata kelola](#fase-5--infrastruktur-dokumentasi--tata-kelola)
7. [Jadwal, Estimasi Upaya & Dependensi](#7-jadwal-estimasi-upaya--dependensi)
8. [Matriks Ketertelusuran Temuan → Tugas](#8-matriks-ketertelusuran-temuan--tugas)
9. [Definition of Done, Risiko & Rollback](#9-definition-of-done-risiko--rollback)
10. [Lampiran: Skrip Reproduksi](#10-lampiran-skrip-reproduksi)

---

## 1. Ringkasan Eksekutif

Aplikasi berfungsi untuk alur dasar (unggah dokumen → Markdown → pratinjau/unduh), tetapi **belum layak dijalankan sebagai layanan publik** dalam kondisi sekarang. Audit menemukan **3 kerentanan kritis yang sudah terbukti dapat dieksploitasi** di lingkungan uji, ditambah sejumlah masalah tinggi pada keandalan dan proses rilis.

**Tiga temuan paling mendesak:**

1. **Path traversal → pembacaan file sembarang (SEC-01, Kritis).** Rute catch-all `GET /{path:path}` di `backend/app.py:135-141` menggabungkan input pengguna ke `os.path.join` tanpa normalisasi. Permintaan `GET /%2e%2e/%2e%2e/%2e%2e/%2e%2e/etc/passwd` mengembalikan isi `/etc/passwd`; `GET /%2e%2e/backend/app.py` mengembalikan kode sumber. Terverifikasi dengan `uvicorn` + `curl --path-as-is`.
2. **SSRF pada konversi URL (SEC-02, Kritis).** Validator `validate_url` berbasis regex mudah dilewati. `http://user@127.0.0.1:8765/api/health` dan `http://0:8765/api/health` berhasil membuat server mengambil endpoint internalnya sendiri. Alamat metadata cloud `169.254.169.254`, IPv6 (`[::1]`, `[fd00::1]`), notasi desimal/heksadesimal, dan redirect tidak diblokir.
3. **SSRF kedua lewat header `X-LLM-Base-URL` (SEC-03, Kritis).** Header ini diteruskan langsung ke klien OpenAI tanpa validasi apa pun, sehingga server dapat dipaksa mengirim permintaan (berikut API key dari pengguna) ke host sembarang, termasuk jaringan internal.

**Temuan tinggi lain yang berdampak langsung pada pengguna:**

- **XSS tersimpan (SEC-04).** Hasil Markdown dirender dengan `marked.parse()` tanpa sanitasi lalu dimasukkan ke `innerHTML`. File `.md`/`.txt`/`.csv` berisi `<img src=x onerror=…>` diteruskan apa adanya oleh markitdown. Payload juga tersimpan di riwayat `localStorage`, dan API key LLM yang ada di `localStorage` ikut bisa dicuri.
- **Event loop terblokir (REL-01).** Konversi sinkron dijalankan di dalam handler `async`. Saat berkas CSV 8,7 MB dikonversi, latensi `GET /api/health` naik dari **6 ms menjadi 4.143 ms**. Satu pengguna dapat membekukan seluruh layanan.
- **CI selalu merah (QA-01).** Tujuh *run* GitHub Actions terakhir di `main` (`e4b358a` s.d. `f41ab9f`) berstatus *failure*. Job `test` bergantung pada job `lint` yang gagal (3 galat ruff, 3 berkas belum diformat, 3 galat mypy), sehingga **tes tidak pernah dijalankan di CI**.
- **Fitur "LLM API key pengguna" tidak berfungsi di produksi (REL-05).** Image Docker hanya memasang `requirements.txt`; paket `openai` dan `markitdown-ocr` tidak ada. Kegagalan impor ditangkap diam-diam, dan pengguna mengira OCR aktif.

**Penilaian keseluruhan (skala 1–5):**

| Dimensi | Skor | Catatan singkat |
|---|:-:|---|
| Keamanan | 1 | Ada 3 celah kritis yang terbukti dapat dieksploitasi |
| Keandalan & kinerja | 2 | Event loop terblokir, tidak ada batas memori/konkurensi |
| Kualitas kode | 3 | Struktur rapi dan modular, tetapi lint/type check gagal |
| Pengujian | 2 | 29 tes, 1 bergantung jaringan, format utama (PDF/DOCX/PPTX/XLSX) tidak diuji |
| CI/CD & ops | 2 | CI merah, dependensi tanpa pin, `.dockerignore` diabaikan git |
| Frontend/UX | 3 | Tampilan baik; ada bug riwayat, penanganan galat, RTL, dan a11y |
| Dokumentasi | 2 | Banyak dokumen kosong/usang; klaim privasi tidak akurat |

**Rekomendasi utama:** kerjakan **Fase 0** (SEC-01 s.d. SEC-04, REL-01, QA-01) sebelum fitur baru apa pun. Total estimasi seluruh rencana ±17–22 hari kerja untuk satu pengembang (rinciannya di Bagian 7).

---

## 2. Metodologi Audit

1. **Telaah statis manual** atas seluruh berkas yang dilacak git (±11.200 baris, termasuk aset dan dokumentasi).
2. **Analisis statis otomatis:** `ruff format --check`, `ruff check`, dan `mypy` sesuai konfigurasi CI (`.github/workflows/test.yml`).
3. **Eksekusi test suite:** `pytest tests/` di Python 3.13 dalam virtualenv terisolasi.
4. **Uji penetrasi terarah (lokal, bukan produksi):** server `uvicorn backend.app:app --port 8765` dijalankan dengan `LLM_API_KEY` palsu, lalu diuji dengan `curl` dan `TestClient` untuk path traversal, SSRF, XSS, CORS, header keamanan, ZIP, dan pemblokiran event loop.
5. **Telaah dependensi:** introspeksi paket `markitdown` 0.1.10 yang terpasang (`ArchiveLimits`, `PdfLimits`, `requests_session`, konverter audio/YouTube).
6. **Telaah riwayat CI:** `gh api repos/lightnet19/markdownconverter/actions/runs`.

**Keterbatasan:**
- Lingkungan uji membatasi akses jaringan keluar, sehingga `test_convert_url` gagal karena proxy (lihat TEST-01). Situs produksi `markitdown.my.id` **tidak** diuji; semua temuan diverifikasi secara lokal.
- Audit tidak mencakup uji beban formal, pemindaian kerentanan dependensi otomatis (`pip-audit`), maupun uji browser lintas peramban. Ketiganya masuk ke rencana (Fase 3).
- Perilaku proxy Render terhadap `%2e%2e`/`%2f` **belum diverifikasi**. Reverse proxy bisa saja menormalisasi sebagian payload, tetapi hal itu tidak boleh dijadikan mitigasi.

---

## 3. Gambaran Sistem Saat Ini

```
Browser (index.html + app.js + i18n.js + marked dari CDN)
   │  POST /api/convert/file   (multipart, header X-LLM-*)
   │  POST /api/convert/url    (JSON {url}, header X-LLM-*)
   │  POST /api/convert/download-zip (JSON)
   │  GET  /api/health
   │  GET  /{path:path}  ← catch-all, menyajikan frontend/
   ▼
FastAPI (1 proses uvicorn, 1 worker)
   ├─ rate_limit_middleware (dict in-memory per IP+path)
   ├─ routers/convert.py ──► utils.safe_convert ──► MarkItDown (singleton)
   │                                   └─► fallback PDF: pdfminer → pdfplumber → pypdfium2
   └─ deps.py: init_markitdown() / get_custom_markitdown() (instans baru per request)
```

| Komponen | Berkas | Baris |
|---|---|---:|
| Aplikasi & middleware | `backend/app.py` | 168 |
| Router konversi | `backend/routers/convert.py` | 184 |
| Utilitas & fallback PDF | `backend/utils.py` | 296 |
| Inisialisasi MarkItDown/OCR | `backend/deps.py` | 100 |
| Logika frontend | `frontend/js/app.js` | 772 |
| i18n | `frontend/js/i18n.js` | 486 |
| Gaya | `frontend/css/style.css` | 1.061 |
| Tes | `tests/test_api.py`, `tests/test_utils.py` | 298 |

---

## 4. Skala Keparahan

| Tingkat | Definisi | Target SLA perbaikan |
|---|---|---|
| **Kritis** | Dapat dieksploitasi dari jarak jauh tanpa autentikasi; kebocoran data server/kredensial atau kompromi infrastruktur | ≤ 24 jam (Fase 0) |
| **Tinggi** | Dampak signifikan pada keamanan pengguna, ketersediaan layanan, atau integritas rilis | ≤ 1 minggu |
| **Sedang** | Cacat fungsional/keamanan yang memerlukan kondisi khusus, atau utang teknis yang menghambat pemeliharaan | ≤ 3 minggu |
| **Rendah** | Kosmetik, konsistensi, atau peningkatan praktik baik | Backlog |

---

## 5. Temuan Audit

Format setiap temuan: **ID · Judul · Keparahan**, lalu Lokasi, Bukti, Dampak, dan Rekomendasi. Langkah implementasinya ada di Bagian 6.

### 5.1 Keamanan (SEC)

#### SEC-01 · Path traversal pada rute catch-all frontend · **Kritis**
- **Lokasi:** `backend/app.py:135-141`
  ```python
  @app.get("/{path:path}")
  async def serve_frontend(path: str):
      file_path = os.path.join(frontend_path, path)
      if os.path.isfile(file_path):
          return FileResponse(file_path)
  ```
- **Bukti (terverifikasi):**
  ```
  $ curl -s --path-as-is "http://127.0.0.1:8765/%2e%2e/%2e%2e/%2e%2e/%2e%2e/etc/passwd"
  root:x:0:0:root:/root:/bin/bash
  $ curl -s --path-as-is "http://127.0.0.1:8765/..%2f..%2f..%2f..%2fetc%2fpasswd"
  root:x:0:0:root:/root:/bin/bash
  $ curl -s --path-as-is "http://127.0.0.1:8765/%2e%2e/backend/app.py"
  import logging ...
  ```
- **Dampak:** Penyerang anonim dapat membaca berkas apa pun yang bisa dibaca proses `appuser`: kode sumber, `/etc/*`, berkas konfigurasi, dan berkas `.env` bila ikut terpasang lewat volume. `/proc/self/environ` kebetulan mengembalikan konten kosong karena ukuran stat-nya 0, tetapi ini tidak boleh dianggap sebagai pengaman.
- **Catatan tambahan:** Rute catch-all juga menelan semua `GET /api/<tidak-ada>` dan menjawabnya dengan `200 index.html` (terverifikasi: `GET /api/nonexistent → 200`). Akibatnya galat klien tersamarkan dan perilaku API menjadi ambigu.
- **Rekomendasi:** Hapus rute catch-all dan rute `/static`. Sajikan frontend dengan `StaticFiles(directory=..., html=True)` yang di-*mount* di `/` setelah semua router API. `StaticFiles` sudah memvalidasi `commonpath`. Tambahkan handler 404 JSON untuk prefiks `/api`.

#### SEC-02 · SSRF pada `POST /api/convert/url` (validator regex dapat dilewati) · **Kritis**
- **Lokasi:** `backend/utils.py:36-67` (`BLOCKED_HOSTS` didefinisikan tetapi tidak pernah dipakai; `_INTERNAL_IP_PATTERN` berbasis regex; `host = parsed.netloc.split(":")[0]`).
- **Bukti (terverifikasi):**

  | URL masukan | Hasil validator | Hasil nyata |
  |---|---|---|
  | `http://user@127.0.0.1:8765/api/health` | Lolos | Server mengambil `/api/health` miliknya sendiri |
  | `http://0:8765/api/health` | Lolos | Server mengambil `/api/health` miliknya sendiri |
  | `http://169.254.169.254/latest/meta-data/` | Lolos | Endpoint metadata cloud (AWS/GCP/Azure) |
  | `http://metadata.google.internal/` | Lolos | Metadata GCP |
  | `http://[::1]/`, `http://[::ffff:127.0.0.1]/`, `http://[fd00::1]/` | Lolos | Loopback/ULA IPv6 |
  | `http://2130706433/`, `http://0x7f000001/` | Lolos | 127.0.0.1 dalam notasi desimal/heksadesimal |
  | `http://LOCALHOST/`, `http://localhost./` | Lolos | Perbandingan peka huruf besar dan titik akhir |
  | `http://100.64.0.1/` | Lolos | CGNAT (sering dipakai jaringan internal PaaS) |
  | `http://127.0.0.1.nip.io/` | Diblokir | Kebetulan cocok regex; DNS publik ke IP privat lain (mis. `10-0-0-1.nip.io`) tetap lolos |
- **Akar masalah tambahan:**
  1. Tidak ada resolusi DNS, sehingga hostname publik yang di-resolve ke IP privat lolos, termasuk lewat DNS rebinding.
  2. `requests.Session` bawaan markitdown mengikuti redirect, sehingga URL publik yang me-redirect ke `http://169.254.169.254` lolos.
  3. `session.get()` di markitdown (`_markitdown.py:554`) dipanggil **tanpa timeout**. `asyncio.wait_for` hanya membatalkan *await*, sementara thread tetap berjalan (lihat REL-02).
  4. Tidak ada batas ukuran respons.
- **Dampak:** Pemindaian port/jaringan internal, pencurian kredensial IAM dari metadata cloud, dan akses ke layanan admin internal. Hasilnya dikembalikan utuh ke penyerang sebagai Markdown.
- **Rekomendasi:** Validator berbasis `ipaddress` + resolusi DNS + pemeriksaan ulang di setiap redirect + *pinning* IP saat koneksi + timeout + batas ukuran respons. Suntikkan `requests_session` kustom ke `MarkItDown(requests_session=...)`. Sebagai pertahanan berlapis, tambahkan pembatasan egress di level jaringan.

#### SEC-03 · SSRF & eksfiltrasi kunci lewat header `X-LLM-Base-URL` · **Kritis**
- **Lokasi:** `backend/routers/convert.py:41-46, 100-105`; `backend/deps.py:244-260`.
- **Bukti (analisis kode):** Nilai header diteruskan mentah ke `OpenAI(api_key=..., base_url=base_url)`. Tidak ada validasi skema, host, maupun allowlist. Header `X-LLM-Model` juga bebas.
- **Dampak:**
  1. SSRF ke host internal (permintaan POST berisi gambar/dokumen pengguna).
  2. Halaman pihak ketiga dapat memanfaatkan CORS `*` (SEC-06) untuk menjadikan server ini relai permintaan.
  3. API key pengguna dikirim ke host mana pun yang disebut header.
- **Rekomendasi:** Wajibkan `https`. Validasi host dengan validator yang sama seperti SEC-02, ditambah allowlist yang dapat dikonfigurasi (`LLM_BASE_URL_ALLOWLIST`, default `api.openai.com`, `api.deepseek.com`, dan seterusnya). Batasi panjang `X-LLM-Model` (regex `^[A-Za-z0-9._:/-]{1,64}$`). Atur `timeout` dan `max_retries` pada klien OpenAI.

#### SEC-04 · Stored/DOM XSS pada pratinjau Markdown · **Tinggi**
- **Lokasi:** `frontend/js/app.js:557-563` (`editorPreview.innerHTML = marked.parse(md, …)`), `app.js:462` (`urlStatus.innerHTML = '❌ ' + err.message`), `app.js:145` (template riwayat).
- **Bukti (terverifikasi):**
  ```
  x.md  → <img src=x onerror=alert(document.domain)>
  x.txt → <img src=x onerror=alert(document.domain)>
  x.csv → | <img src=x onerror=alert(document.domain)> |
  ```
  Konverter teks/CSV/Markdown meneruskan HTML mentah. `marked` (tanpa opsi sanitasi sejak v5) merendernya sebagai HTML aktif. Konversi URL juga rentan: markitdown mengirim header `Accept: text/markdown` sehingga server yang menjawab Markdown akan diteruskan apa adanya.
- **Dampak:** Eksekusi JavaScript di origin aplikasi ketika pengguna mengonversi dokumen/URL dari pihak lain, yang merupakan kasus penggunaan utama aplikasi ini. Payload **persisten** di riwayat `localStorage` dan dapat mencuri `markitdown-llm-key`.
- **Rekomendasi:** Sanitasi dengan DOMPurify setelah `marked.parse`, ganti semua `innerHTML` berisi data dinamis menjadi `textContent`/DOM API, terapkan CSP ketat (SEC-07), dan *pin* serta *vendor* library (SEC-05).

#### SEC-05 · Skrip pihak ketiga tanpa versi dan tanpa SRI · **Tinggi**
- **Lokasi:** `frontend/index.html:44-45`: `<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js" crossorigin="anonymous" defer>`.
- **Dampak:** Rilis `marked` versi mayor baru dapat langsung memecah aplikasi (perubahan API), dan kompromi CDN/paket akan langsung menjadi eksekusi kode di origin aplikasi. Tanpa atribut `integrity`, `crossorigin` tidak memberi perlindungan apa pun.
- **Rekomendasi:** *Vendor* `marked@<versi pasti>` dan `dompurify@<versi pasti>` ke `frontend/vendor/`, sajikan dari origin sendiri, dan catat versinya di `frontend/vendor/VERSIONS.md`. Alternatif: CDN dengan versi pasti + `integrity="sha384-…"`.

#### SEC-06 · CORS wildcard dengan `allow_credentials=True` · **Sedang**
- **Lokasi:** `backend/app.py:96-102`.
- **Bukti (terverifikasi):** `OPTIONS /api/convert/file` dengan `Origin: https://evil.com` dijawab `access-control-allow-origin: https://evil.com` dan `access-control-allow-credentials: true`. Starlette memantulkan origin karena kombinasi `*` + credentials.
- **Dampak:** Situs mana pun dapat memakai API ini dari browser korban (kuota konversi, LLM relay via SEC-03). Belum ada cookie sesi, tetapi konfigurasi ini akan menjadi celah begitu autentikasi ditambahkan.
- **Rekomendasi:** `ALLOWED_ORIGINS` dari env (default: origin produksi), `allow_credentials=False`, `allow_methods=["GET","POST"]`, `allow_headers=["Content-Type","X-LLM-API-Key","X-LLM-Base-URL","X-LLM-Model"]`.

#### SEC-07 · Tidak ada header keamanan HTTP · **Sedang**
- **Bukti (terverifikasi):** `GET /` tidak mengirim `Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options`/`frame-ancestors`, `Referrer-Policy`, `Strict-Transport-Security`, maupun `Permissions-Policy`.
- **Dampak:** Tidak ada lapisan mitigasi XSS (SEC-04), clickjacking, atau *MIME sniffing*.
- **Rekomendasi:** Middleware header keamanan (rincian di F1-05).

#### SEC-08 · Kebocoran detail internal dalam pesan galat · **Sedang**
- **Lokasi:** `backend/app.py:163-168` (`"Internal server error: {str(exc)}"`), `routers/convert.py:128-134`, `utils.py:283-295`.
- **Bukti:** Konversi URL mengembalikan pesan seperti `HTTPConnectionPool(host='::1', port=8765): Max retries exceeded … NameResolutionError`. Dengan pesan semacam ini, SSRF menjadi oracle pemindai port: penyerang bisa membedakan *connection refused*, *timeout*, dan *name resolution*.
- **Rekomendasi:** Kembalikan pesan generik berkode (`{"error": {"code": "URL_FETCH_FAILED", "message": "..."}}`) beserta `request_id`. Detail lengkap dan traceback cukup dicatat di log server.

#### SEC-09 · Penyimpanan API key LLM di `localStorage` · **Sedang**
- **Lokasi:** `frontend/js/app.js:64-79`.
- **Dampak:** Kunci tersimpan permanen dalam teks polos, dapat dibaca skrip apa pun di origin (lihat SEC-04/SEC-05) dan bertahan di perangkat bersama. Teks UI ("Keys are stored locally") menyesatkan karena kunci tetap **dikirim ke server** pada setiap konversi.
- **Rekomendasi:** Default ke `sessionStorage`, sediakan kotak centang "Ingat di perangkat ini" (opt-in) dan tombol "Hapus kunci", tambahkan `autocomplete="off"` pada input, dan perbaiki teks i18n agar jujur ("dikirim ke server kami hanya untuk diteruskan ke penyedia LLM; tidak disimpan").

#### SEC-10 · Dokumentasi API publik dan informasi internal di `/api/health` · **Rendah**
- **Bukti:** `/docs` dan `/openapi.json` → `200`. `/api/health` membuka daftar 18 konverter dan nama model OCR, serta mengakses atribut privat `md._converters`.
- **Rekomendasi:** Matikan `docs_url`/`openapi_url` di produksi lewat env (`EXPOSE_DOCS=false`), dan perkecil `/api/health` menjadi `{"status":"ok"}`. Informasi kapabilitas (format, status OCR tanpa nama model) dipindah ke `/api/info`.

#### SEC-11 · Sanitasi nama berkas belum lengkap · **Rendah**
- **Lokasi:** `backend/utils.py:73-81`.
- **Bukti:** `sanitize_filename("..") == ".."`, `sanitize_filename(".") == "."`, dan karakter kontrol Unicode seperti `U+202E` (RLO) lolos. Karena nama hanya dipakai di ZIP dan respons, risikonya rendah, tetapi `..`/`.` sebagai nama entri ZIP tetap tidak diinginkan.
- **Rekomendasi:** Normalisasi NFKC, buang kategori Unicode `Cc`/`Cf`, tolak nama `.`/`..`/nama yang hanya berisi titik, dan batasi panjang (≤ 200 karakter).

### 5.2 Kinerja & Keandalan (REL)

#### REL-01 · Konversi sinkron memblokir event loop · **Tinggi**
- **Lokasi:** `backend/routers/convert.py:71` (`safe_convert(md, content, filename)` dipanggil langsung di `async def convert_file`).
- **Bukti (terverifikasi):** Latensi `GET /api/health` = **6 ms** saat idle dan **4.143 ms** saat satu konversi CSV 8,7 MB berjalan.
- **Dampak:** Satu unggahan besar (atau 10 berkas × 50 MB) membekukan semua pengguna, termasuk health check Render, yang dapat memicu restart berulang.
- **Rekomendasi:** Jalankan konversi di luar event loop (*thread pool* untuk jangka pendek, *process pool* dengan kill-on-timeout untuk jangka menengah), dengan semaphore konkurensi global.

#### REL-02 · Timeout konversi URL tidak benar-benar menghentikan kerja · **Tinggi**
- **Lokasi:** `routers/convert.py:111-114`.
- **Dampak:** `asyncio.wait_for(asyncio.to_thread(...))` hanya meninggalkan thread. Karena `requests` tanpa timeout, thread bisa menggantung tanpa batas. Serangan dengan banyak URL lambat (*slowloris* sisi upstream) akan menghabiskan thread pool default (`min(32, cpu+4)`), lalu seluruh `to_thread` di aplikasi ikut macet.
- **Rekomendasi:** Timeout di level `requests` (`(connect=5, read=20)`), batas ukuran respons, dan batas waktu total per konversi di *process pool*.

#### REL-03 · Tidak ada batas memori/beban yang efektif · **Tinggi**
- **Lokasi:** `routers/convert.py:52-68`.
- **Rincian:**
  1. `await file.read()` membaca seluruh berkas ke memori **sebelum** ukurannya dicek.
  2. Satu batch bisa mencapai 10 × 50 MB = 500 MB data mentah, di luar amplifikasi parser (PDF/XLSX bisa berkali lipat).
  3. Tidak ada batas ukuran *request body* total.
  4. `POST /api/convert/download-zip` menerima JSON tanpa batas jumlah item maupun panjang `markdown`.
  5. Fallback PDF (`utils.py:92-210`) memanggil pdfminer, pdfplumber, dan pypdfium2 **berurutan** untuk setiap PDF yang gagal, tanpa `PdfLimits`, sehingga satu PDF jahat diproses hingga 4 kali.
  6. `ArchiveLimits`/`PdfLimits` markitdown tidak dikonfigurasi (memakai default 128 MB).
- **Rekomendasi:** Validasi `Content-Length` di middleware, baca unggahan per *chunk* dengan batas, turunkan default ke 20 MB/berkas dan 50 MB/batch (dapat dikonfigurasi), konfigurasikan `PdfLimits`/`ArchiveLimits` eksplisit, batasi payload ZIP, dan jalankan fallback PDF hanya untuk kelas galat parser tertentu.

#### REL-04 · Rate limiter in-memory tidak tepat di balik proxy · **Tinggi**
- **Lokasi:** `backend/app.py:31-74`, `Dockerfile:49`.
- **Rincian:**
  1. Uvicorn dijalankan tanpa `--proxy-headers`/`--forwarded-allow-ips`. Di balik proxy Render, `request.client.host` adalah IP proxy, sehingga **semua pengguna berbagi satu kuota** (30 unggahan/menit untuk seluruh dunia).
  2. Kunci `_request_log` tidak pernah dihapus (pertumbuhan memori tak terbatas per IP unik).
  3. Struktur ini tidak aman untuk multi-worker/multi-instance.
  4. `slowapi` terdaftar di `requirements.txt` tetapi tidak dipakai.
  5. Batas dihitung per request, bukan per berkas: 30 request × 10 berkas = 300 konversi/menit/IP.
- **Rekomendasi:** Aktifkan proxy headers dengan `forwarded-allow-ips` yang sesuai (lihat F2-04), gunakan satu implementasi (slowapi *atau* modul sendiri yang diuji) dengan pembersihan kunci, hitung bobot per berkas, dan siapkan backend Redis jika skala horizontal dibutuhkan.

#### REL-05 · Fitur OCR/API key pengguna gagal diam-diam · **Tinggi**
- **Lokasi:** `backend/deps.py:244-260`, `Dockerfile:15-16`, `requirements-ocr.txt`.
- **Bukti:** `pip show openai markitdown-ocr` di lingkungan dari `requirements.txt` → *not found*. `get_custom_markitdown` menangkap `Exception`, hanya memberi *warning*, lalu mengembalikan `MarkItDown()` polos. Respons tetap 200 tanpa indikasi bahwa OCR tidak berjalan.
- **Dampak:** Pengguna memasukkan API key, mengira OCR aktif, padahal hasilnya kosong atau tanpa OCR.
- **Rekomendasi:** Tambahkan build-arg `INSTALL_OCR=true` di Dockerfile. Bila klien mengirim `X-LLM-API-Key` sementara dependensi OCR tidak tersedia, kembalikan `501`/`422` dengan kode `OCR_UNAVAILABLE`. Ekspos `ocr.available` di `/api/info` agar frontend dapat menyembunyikan panel.

#### REL-06 · Instans MarkItDown dibuat ulang setiap request ber-API-key · **Sedang**
- **Lokasi:** `deps.py:244-260`.
- **Dampak:** Biaya inisialisasi 18 konverter dan plugin berulang. Tidak ada timeout/`max_retries` pada klien OpenAI sehingga satu panggilan LLM yang lambat menahan worker.
- **Rekomendasi:** Cache instans berdasarkan `(sha256(api_key), base_url, model)` dengan `cachetools.TTLCache(maxsize=32, ttl=600)`. Cache tidak boleh menyimpan kunci mentah sebagai *key* log. Pasang `OpenAI(timeout=60, max_retries=1)`.

#### REL-07 · Penanganan galat `safe_convert` terlalu luas · **Sedang**
- **Lokasi:** `utils.py:261` (`except (FileConversionException, Exception)`).
- **Dampak:** `MemoryError`, `KeyboardInterrupt`-like, atau bug pemrograman ikut ditangkap dan memicu tiga fallback PDF. Pesan galat mentah diteruskan ke klien.
- **Rekomendasi:** Tangkap `FileConversionException` dan galat parser spesifik (`pdfminer.pdfparser.PDFSyntaxError`, `pdfminer.psparser.PSException`, `ValueError`). Biarkan `MemoryError` naik ke handler global. Batasi fallback hanya untuk PDF yang **gagal parsing**, bukan yang gagal karena limit.

#### REL-08 · Rute API tak dikenal mengembalikan 200 HTML · **Sedang**
- Lihat catatan SEC-01. `GET /api/nonexistent → 200 index.html`. Klien dan monitoring tidak bisa membedakan galat.

#### REL-09 · Duplikasi entri ZIP · **Rendah**
- **Bukti (terverifikasi):** `[{"filename":"a.txt"}, {"filename":"a.pdf"}]` menghasilkan ZIP dengan dua entri `a.md` (Python memberi `UserWarning: Duplicate name`). Saat diekstrak, salah satunya hilang.
- **Rekomendasi:** De-duplikasi nama (`a.md`, `a (2).md`) dan kembalikan `400` bila daftar kosong (saat ini `{"files":[]}` menghasilkan ZIP 22 byte).

### 5.3 Kualitas Kode & CI (QA)

#### QA-01 · CI gagal di semua commit `main` sejak `e4b358a` · **Tinggi**
- **Bukti:**
  - `gh api …/actions/runs` → `e4b358a, 9259087, 34d09dd, e852cc1, 87f28fd, b2cbae2, f41ab9f` semuanya `failure`.
  - Reproduksi lokal:
    - `ruff format --check`: 3 berkas akan diformat ulang (`backend/deps.py`, `backend/routers/convert.py`, `backend/app.py`).
    - `ruff check`: `W293` di `deps.py:91` dan `convert.py:49`; `I001` di `convert.py:1`.
    - `mypy`: 3 galat di `deps.py:87,92` (`kwargs: dict[str, Any]` tidak dideklarasikan di `get_custom_markitdown`, sehingga terinfer `dict[str, bool]`; bentrok dengan tanda tangan `MarkItDown(archive_limits=…, pdf_limits=…)` di markitdown 0.1.10).
  - Karena `test: needs: lint`, **job tes tidak pernah berjalan**.
- **Rekomendasi:** Perbaiki galat, tambahkan pre-commit hook, dan aktifkan *branch protection* agar `main` tidak bisa menerima commit merah.

#### QA-02 · Dependensi tanpa pin dan tanpa lockfile · **Tinggi**
- **Lokasi:** `backend/requirements.txt` (`markitdown[all]` tanpa versi; sisanya hanya `>=`).
- **Bukti:** Galat mypy pada QA-01 muncul karena markitdown bergeser ke 0.1.10 yang menambah parameter bertipe. Build hari ini berbeda dengan build kemarin. `markitdown[all]` juga menarik paket berat yang tidak dibutuhkan (Azure Document Intelligence, YouTube transcript, dan lain-lain).
- **Rekomendasi:** Pin versi pasti di `requirements.in` → kompilasi ke `requirements.txt` ber-hash (`pip-compile --generate-hashes` atau `uv pip compile`), pilih *extras* spesifik (`markitdown[pdf,docx,pptx,xlsx,xls,outlook]`), lalu Dependabot dan `pip-audit` di CI.

#### QA-03 · Dependensi mati dan salah tempat · **Rendah**
- `slowapi` tidak dipakai. `httpx` hanya dibutuhkan `TestClient`, jadi seharusnya pindah ke `requirements-dev.txt`. `BLOCKED_HOSTS` di `utils.py:36-42` adalah konstanta mati.

#### QA-04 · Duplikasi konstanta & "angka ajaib" lintas lapisan · **Rendah**
- `version="0.1.0"` di `app.py:91` dan `convert.py:181`. `MAX_FILE_SIZE`/`MAX_FILES` diduplikasi di `app.js:8-9` (tidak sinkron dengan env server). Default model `"gpt-4o"` ditulis di 5 tempat.
- **Rekomendasi:** Modul `backend/config.py` berbasis `pydantic-settings`, versi dari satu sumber, dan frontend membaca batas dari `/api/info`.

#### QA-05 · Konfigurasi dibaca saat impor modul · **Rendah**
- `utils.py:28-30` dan `app.py:31-34` membaca env saat impor, sehingga tes tidak bisa mengubah batas tanpa *reload* modul (lihat TEST-03).
- **Rekomendasi:** Objek `Settings` yang di-inject lewat `Depends(get_settings)` dengan `lru_cache`.

#### QA-06 · Ketergantungan pada atribut privat library · **Rendah**
- `md._converters` di `deps.py` dan `convert.py:178` berisiko rusak setiap upgrade markitdown.
- **Rekomendasi:** Hapus dari health check. Bila tetap diperlukan, bungkus dalam fungsi dengan `getattr(..., [])` dan tes kontrak.

### 5.4 Pengujian (TEST)

#### TEST-01 · Tes bergantung pada jaringan eksternal · **Sedang**
- `test_convert_url` dan `test_rate_limit_url` memanggil `https://example.com` sungguhan. Di lingkungan audit, `test_convert_url` gagal (`403 … agent proxy`). Sebaliknya, `test_rate_limit_url` **tetap lulus** karena endpoint mengembalikan `200` walau konversi gagal (SEC-08/REL-08), sehingga tes ini memberi rasa aman palsu.
- **Rekomendasi:** Server HTTP lokal (`pytest-httpserver`) + *dependency override* resolver SSRF untuk tes. Tandai tes jaringan sungguhan dengan `@pytest.mark.network` dan jangan jalankan secara default.

#### TEST-02 · Fixture format utama tidak pernah dipakai · **Sedang**
- `tests/test_files/` berisi `sample.pdf`, `.docx`, `.pptx`, `.xlsx`, `.xls`, tetapi `grep test_files tests/*.py` → **0 rujukan**. Akibatnya format yang menjadi nilai jual utama, termasuk seluruh jalur fallback PDF, tidak teruji.

#### TEST-03 · Keadaan global bocor antar-tes · **Rendah**
- Tes rate limit memodifikasi `_request_log` global dan membuat 30–40 request nyata. Urutan tes memengaruhi hasil, dan durasinya lambat.

#### TEST-04 · Tidak ada tes keamanan/regresi, frontend, maupun cakupan · **Sedang**
- Tidak ada tes untuk path traversal, varian SSRF, header keamanan, ZIP, batas ukuran, maupun perilaku frontend. Tidak ada pengukuran *coverage*.

### 5.5 Frontend, UX & Aksesibilitas (FE)

#### FE-01 · Skema galat tidak konsisten antara backend dan frontend · **Sedang**
- Backend memakai tiga bentuk: `{"error": "..."}` (429, handler global), `{"detail": "..."}` (HTTPException), dan `{"detail": [{...}]}` (validasi Pydantic). `app.js:384` hanya membaca `err.detail`, sehingga pesan 429 hilang (muncul "Server error 429" generik) dan galat validasi tampil sebagai `[object Object]`.

#### FE-02 · Bug riwayat konversi · **Sedang**
- **Lokasi:** `app.js:134-176, 472-497`.
- **Rincian:**
  1. Hasil URL **tidak pernah tersimpan** karena tidak punya `filename` (kondisi `r.filename && r.markdown`).
  2. Membuka item riwayat memanggil `renderResults()` → `saveResultsToHistory()`, sehingga entri **terduplikasi** setiap kali diklik.
  3. `localStorage.setItem` dapat melempar `QuotaExceededError` (20 × Markdown berukuran MB melebihi kuota ±5 MB). Galat ini terjadi di dalam `try` pada `xhr.onload`, sehingga pengguna melihat toast **"Invalid response"** padahal konversinya berhasil.
  4. Riwayat menyimpan Markdown mentah, yang menjadi vektor XSS persisten (SEC-04).

#### FE-03 · Nama unduhan untuk hasil URL · **Rendah**
- Hasil URL diunduh sebagai `converted.md`. Sebaiknya memakai `title` atau hostname+path yang disanitasi.

#### FE-04 · Status berkas dapat salah indeks · **Rendah**
- Tombol hapus berkas tidak dinonaktifkan selama konversi. `updateFileStatuses` memetakan hasil ke elemen DOM berdasarkan indeks, sehingga status dapat tertukar bila pengguna menghapus berkas saat proses berlangsung.

#### FE-05 · i18n belum tuntas · **Rendah**
- String keras berbahasa Inggris: statistik editor (`app.js:573` "Chars/Words/Lines"), `title="Remove file"` (`app.js:282`), "Preview error", "OCR enabled:", serta nama tema mentah `dark`/`light` pada toast. `I18N.t` hanya mengganti kemunculan **pertama** setiap placeholder (`String.replace` non-global).

#### FE-06 · Bahasa Arab tanpa dukungan RTL · **Sedang**
- `syncHtmlLang` hanya mengatur `lang`, tidak mengatur `dir="rtl"`. Tidak ada aturan `[dir="rtl"]` di `style.css`. Tata letak Arab menjadi terbalik secara semantik.

#### FE-07 · Aksesibilitas (WCAG 2.2) · **Sedang**
- **Rincian:**
  1. `#dropZone` adalah `<div>` yang dapat diklik tanpa `role="button"`/`tabindex="0"`/handler `Enter`/`Space`, sehingga unggah via keyboard tidak mungkin dilakukan (SC 2.1.1).
  2. `#toastContainer` tanpa `aria-live`, sehingga pembaca layar tidak mengumumkan status (SC 4.1.3).
  3. Tab input memiliki `role="tab"` tetapi tanpa `aria-controls`, `role="tabpanel"`, maupun navigasi panah. Tab hasil (`.result-tab`) tidak memiliki peran tab.
  4. Tidak ada `prefers-reduced-motion` di CSS.
  5. Shortcut `Ctrl+Shift+C` menimpa pintasan Inspect Element di Chrome/Edge.
  6. `navigator.platform` sudah usang.

#### FE-08 · Pratinjau memuat gambar remote · **Rendah (privasi)**
- Markdown hasil dapat memuat `![](https://tracker…)`. Pratinjau akan memanggil host pihak ketiga dan membocorkan IP pengguna. Pertimbangkan opsi "blokir gambar eksternal" (default aktif) lewat hook DOMPurify.

### 5.6 Infrastruktur & Deployment (OPS)

#### OPS-01 · `.dockerignore` diabaikan oleh git · **Sedang**
- `.gitignore:26` memuat `.dockerignore`, sehingga berkas ini tidak pernah ada di repo. Build context mengirim `.git/`, `tests/`, `docs/`, dan `.env` lokal (bila ada) ke Docker daemon. `COPY` hanya menyalin `backend/`/`frontend/`, tetapi context yang besar memperlambat build dan berisiko bocor bila Dockerfile diubah.

#### OPS-02 · Dockerfile belum siap produksi · **Sedang**
- **Rincian:**
  1. Tidak ada `--proxy-headers`/`--forwarded-allow-ips` (REL-04).
  2. Satu worker tanpa `--limit-concurrency`/`--timeout-keep-alive`.
  3. Dependensi OCR tidak dapat dipasang (REL-05).
  4. Base image `python:3.12-slim` tanpa *digest pin*.
  5. Paket di `/home/appuser/.local` dimiliki root (`chown` hanya `/app`). Saat ini aman, tetapi rapuh.
  6. `gcc` mungkin tidak diperlukan karena semua dependensi tersedia sebagai wheel. Hal ini perlu diverifikasi.

#### OPS-03 · `docker-compose.yml` adalah konfigurasi dev, tetapi didokumentasikan untuk produksi · **Rendah**
- Ada `--reload` dan bind-mount kode sumber, sementara `DEPLOYMENT.md` menyebutnya "Local Production Deployments".

#### OPS-04 · `render.yaml` tidak valid untuk repo ini · **Sedang**
- `repo: https://github.com/yourusername/markdownconverter` adalah placeholder. `LLM_API_KEY` diisi `value: ""` dalam berkas yang di-commit; untuk secret seharusnya `sync: false`. Kunci `env: docker` adalah sintaks lama, dan Blueprint Render terkini memakai `runtime: docker` (perlu dicek ulang di dokumentasi Render saat implementasi). `DEPLOYMENT.md` menampilkan konfigurasi yang **berbeda** (runtime Python 3.10 + `buildCommand`), sehingga dokumen dan berkas saling bertentangan.

#### OPS-05 · Tidak ada observabilitas · **Rendah**
- Tidak ada request ID, log terstruktur (JSON), metrik (jumlah konversi, durasi, kegagalan per format), maupun *error tracking*.

### 5.7 Dokumentasi, Klaim Privasi & Aset (DOC)

#### DOC-01 · Klaim privasi tidak akurat · **Tinggi (kepatuhan/reputasi)**
- README, `llms.txt`, dan `SECURITY.md` menyatakan "Zero Storage", "Privacy-first: files never stored", "Data is immediately discarded", dan "No analytics/trackers". Faktanya:
  1. Konverter audio markitdown memanggil `recognize_google` (`converters/_transcribe_audio.py:59`), sehingga **audio pengguna dikirim ke Google Web Speech API**.
  2. Dengan API key LLM, isi berkas dikirim ke penyedia LLM pihak ketiga.
  3. Google Fonts dimuat dari `fonts.googleapis.com` (IP pengguna terkirim ke Google; relevan untuk GDPR).
  4. `marked` dimuat dari jsDelivr.
  5. Konversi URL dilakukan oleh server, sehingga IP server-lah yang terlihat oleh target.
- **Rekomendasi:** Halaman kebijakan privasi yang jujur, label per-format ("Audio diproses oleh Google Speech API"), *self-host* font, atau nonaktifkan konverter audio bila tidak diinginkan.

#### DOC-02 · Dokumentasi kosong, usang, atau salah · **Sedang**
- **Berkas kosong (0 byte):** `docs/AGENTS.md`, `docs/DEPLOYMENT_VPS.md`, `docs/TASK_INSTRUCTIONS.md`, `docs/# MarkItDown Web App Converter — Impleme.prompt.md` (nama berkas diawali `#` dan berisi spasi, yang merusak skrip shell; terbukti saat `wc -l $(git ls-files)`).
- **Isi yang salah:**
  - `ARCHITECTURE.md` menyebut `backend/convert.py`, padahal lokasinya `backend/routers/convert.py`, serta *rate limit* 30/60 dtk untuk semua endpoint (aktual: 30/10/20).
  - `SECURITY.md` tidak memuat kanal pelaporan kerentanan.
  - `TESTING.md` mengklaim ada tes MIME untuk `/robots.txt` dkk., padahal tidak ada; perintahnya juga khusus Windows.
  - README: `pip install -e ".[all]"` tidak akan berhasil karena `pyproject.toml` tidak memiliki tabel `[project]`; URL clone masih placeholder `your-username`.

#### DOC-03 · Aset gambar salah format & ukuran · **Rendah**
- `favicon.png`, `icon-180.png`, dan `og-banner.png` sebenarnya **JPEG 1024×1024** berekstensi `.png`. `favicon.png` dan `icon-180.png` identik byte demi byte (MD5 `a4a91017…`, 307 KB). Padahal favicon idealnya ≤ 5 KB, dan `og:image` dideklarasikan 1200×630 sementara ukuran nyatanya 1024×1024.

#### DOC-04 · SEO/kebijakan crawler · **Rendah**
- `ai.txt` mengizinkan "Training" dan `robots.txt` mengizinkan `Bytespider`. Ini keputusan bisnis yang sah, tetapi sebaiknya diambil secara sadar. `sitemap.xml` memiliki `lastmod` statis. `<meta name="keywords">` tidak berpengaruh di mesin pencari utama.

---

## 6. Rencana Perbaikan Bertahap

**Konvensi:**
- Setiap tugas memiliki ID `F<fase>-<nomor>`, daftar berkas, langkah, cuplikan kode acuan, dan **kriteria penerimaan (KP)** yang dapat diuji.
- Setiap fase dikerjakan di cabang tersendiri (`fix/phase-0-hotfix`, `sec/phase-1-hardening`, …) dan digabung lewat PR dengan CI hijau.
- Cuplikan kode adalah **rancangan acuan**, bukan kode final. Sesuaikan saat implementasi dan validasi dengan tes.

---

### Fase 0 — Hotfix Darurat (≤ 24 jam)

Tujuan: menutup celah yang dapat dieksploitasi hari ini dan memulihkan CI. Perubahan dibuat minimal agar mudah ditinjau dan di-*rollback*.

#### F0-01 · Tutup path traversal (SEC-01, REL-08)
**Berkas:** `backend/app.py`
**Langkah:**
1. Hapus rute `/static` mount, `serve_index`, `serve_frontend`, dan empat rute SEO individual.
2. Tambahkan handler 404 JSON khusus `/api/*`, lalu mount frontend **paling akhir**:
   ```python
   from pathlib import Path
   from fastapi.staticfiles import StaticFiles

   FRONTEND_DIR = (Path(__file__).resolve().parent.parent / "frontend").resolve()

   @app.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
                  include_in_schema=False)
   async def api_not_found(rest: str):
       return JSONResponse(status_code=404,
                           content={"error": {"code": "NOT_FOUND", "message": "Endpoint not found"}})

   if FRONTEND_DIR.is_dir():
       app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
   ```
   `StaticFiles` menolak path di luar `directory` (pemeriksaan `os.path.commonpath`) dan menebak MIME `text/plain` untuk `.txt` dan `application/xml` untuk `.xml`, sehingga rute SEO khusus tidak lagi diperlukan.
3. Pastikan `include_router(convert.router, prefix="/api")` dan handler `api_not_found` didaftarkan **sebelum** `app.mount("/")`.

**KP:**
- `curl --path-as-is "$BASE/%2e%2e/%2e%2e/etc/passwd"` → `404`, bukan isi berkas.
- `curl --path-as-is "$BASE/..%2fbackend%2fapp.py"` → `404`.
- `GET /api/nonexistent` → `404` JSON.
- `GET /`, `/css/style.css`, `/js/app.js`, `/robots.txt` (Content-Type `text/plain`), `/sitemap.xml` (`application/xml`) → `200`.
- Tes regresi `tests/test_security.py::test_path_traversal[...]` (parametris ≥ 6 payload) lulus.

#### F0-02 · Validator URL anti-SSRF (SEC-02)
**Berkas:** `backend/security/url_guard.py` (baru), `backend/utils.py`, `backend/routers/convert.py`
**Langkah:**
1. Buat modul validator berbasis `ipaddress` + resolusi DNS:
   ```python
   import ipaddress
   import socket
   from urllib.parse import urlsplit

   ALLOWED_SCHEMES = {"http", "https"}
   ALLOWED_PORTS = {80, 443, 8080, 8443}  # dapat dikonfigurasi

   class UnsafeURLError(ValueError):
       pass

   def _is_public(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
       if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
           ip = ip.ipv4_mapped
       return ip.is_global and not (
           ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast
           or ip.is_reserved or ip.is_unspecified
       )

   def resolve_public_ips(host: str, port: int) -> list[str]:
       try:
           infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
       except socket.gaierror as e:
           raise UnsafeURLError("Host cannot be resolved") from e
       ips = {info[4][0] for info in infos}
       if not ips or not all(_is_public(ipaddress.ip_address(ip)) for ip in ips):
           raise UnsafeURLError("URL resolves to a non-public address")
       return sorted(ips)

   def validate_public_url(url: str) -> str:
       url = url.strip()
       if len(url) > 2048:
           raise UnsafeURLError("URL too long")
       parts = urlsplit(url)
       if parts.scheme.lower() not in ALLOWED_SCHEMES:
           raise UnsafeURLError("Only http and https URLs are allowed")
       if parts.username or parts.password:
           raise UnsafeURLError("Credentials in URL are not allowed")
       host = (parts.hostname or "").rstrip(".").lower()  # menangani [::1], userinfo, huruf besar
       if not host:
           raise UnsafeURLError("URL must have a valid host")
       port = parts.port or (443 if parts.scheme == "https" else 80)
       if port not in ALLOWED_PORTS:
           raise UnsafeURLError("Port not allowed")
       resolve_public_ips(host, port)
       return url
   ```
   Catatan: `ip.is_global` sudah menolak `100.64.0.0/10`, `169.254.0.0/16`, ULA `fc00::/7`, dan sebagainya. `socket.getaddrinfo("2130706433")`/`("0x7f000001")` akan di-resolve ke `127.0.0.1`, sehingga ikut tertolak.
2. Buat `requests.Session` aman yang **memvalidasi ulang setiap redirect** dan memasang timeout default:
   ```python
   import requests

   class SafeSession(requests.Session):
       def __init__(self, timeout=(5, 20), max_redirects=5):
           super().__init__()
           self.max_redirects = max_redirects
           self._timeout = timeout

       def request(self, method, url, **kwargs):
           validate_public_url(url)
           kwargs.setdefault("timeout", self._timeout)
           return super().request(method, url, **kwargs)

       def get_redirect_target(self, resp):
           target = super().get_redirect_target(resp)
           if target:
               absolute = requests.compat.urljoin(resp.url, target)
               validate_public_url(absolute)
           return target
   ```
3. Inisialisasi `MarkItDown(requests_session=SafeSession(), ...)` di `deps.py` (singleton maupun instans kustom).
4. Ganti `validate_url` di router dengan `validate_public_url`. Pertahankan `validate_url` sebagai alias sementara agar tes lama tetap berjalan, lalu hapus di Fase 3.
5. **Mitigasi DNS rebinding (TOCTOU):** di Fase 1 (F1-02) tambahkan `HTTPAdapter` kustom yang mengunci koneksi ke IP yang sudah divalidasi. Untuk hotfix, validasi ganda (sebelum request + saat redirect) sudah menutup semua bypass yang terverifikasi.

**KP:**
- Seluruh 14 URL "Lolos" di tabel SEC-02 → `422` dengan kode `UNSAFE_URL`.
- URL publik yang me-redirect ke `http://127.0.0.1/` → ditolak (tes dengan `pytest-httpserver` + resolver yang di-*mock*).
- `https://example.com` tetap diterima (tes unit dengan `socket.getaddrinfo` di-*monkeypatch*).

#### F0-03 · Validasi `X-LLM-Base-URL` dan `X-LLM-Model` (SEC-03)
**Berkas:** `backend/routers/convert.py`, `backend/deps.py`, `backend/config.py` (baru, minimal)
**Langkah:**
1. Tambahkan `LLM_BASE_URL_ALLOWLIST` (env, dipisah koma; default: `api.openai.com,api.deepseek.com,api.moonshot.cn,dashscope.aliyuncs.com`). Nilai default ini perlu dikonfirmasi pemilik produk.
2. Buat fungsi `parse_llm_headers(api_key, base_url, model)` yang melakukan:
   - `base_url` kosong → default OpenAI.
   - `urlsplit(base_url)`: skema wajib `https`, `hostname` harus ada di allowlist, lalu `validate_public_url(base_url)`.
   - `model` cocok dengan `^[A-Za-z0-9._:/-]{1,64}$`.
   - `api_key` panjang 8–256 dan tanpa spasi atau karakter kontrol.
   - Jika gagal → `HTTPException(422, {"code": "INVALID_LLM_CONFIG", ...})`.
3. Pakai satu dependency FastAPI `Depends(get_converter)` untuk kedua endpoint agar logika tidak terduplikasi.
4. `OpenAI(api_key=..., base_url=..., timeout=60, max_retries=1, http_client=httpx.Client(follow_redirects=False))`.

**KP:**
- `X-LLM-Base-URL: http://169.254.169.254/` → `422`.
- `X-LLM-Base-URL: https://evil.example.com/v1` (tidak di allowlist) → `422`.
- Header valid diterima (tes dengan `OpenAI` di-*mock*).

#### F0-04 · Sanitasi pratinjau & hilangkan `innerHTML` dinamis (SEC-04, SEC-05)
**Berkas:** `frontend/index.html`, `frontend/js/app.js`, `frontend/vendor/marked.min.js` (baru), `frontend/vendor/purify.min.js` (baru), `frontend/vendor/VERSIONS.md` (baru)
**Langkah:**
1. Unduh `marked` dan `dompurify` dengan versi pasti dari npm (`npm pack marked@<x.y.z> dompurify@<x.y.z>`), salin berkas *min* ke `frontend/vendor/`, dan catat versi + SHA-256 di `VERSIONS.md`.
2. Ganti tag skrip CDN:
   ```html
   <script src="/vendor/marked.min.js" defer></script>
   <script src="/vendor/purify.min.js" defer></script>
   ```
3. Ubah `renderPreview`:
   ```js
   function renderPreview(md) {
     try {
       var html = marked.parse(md, { breaks: true });
       editorPreview.innerHTML = DOMPurify.sanitize(html, {
         USE_PROFILES: { html: true },
         FORBID_TAGS: ['style', 'form', 'input', 'button', 'iframe'],
         FORBID_ATTR: ['style'],
       });
     } catch (e) {
       editorPreview.textContent = I18N.t('preview.error');
     }
   }
   ```
4. Ganti `urlStatus.innerHTML = '❌ ' + err.message` (`app.js:462`) dengan `urlStatus.textContent = '❌ ' + err.message`. Audit semua `innerHTML` (`grep -n innerHTML frontend/js/*.js`) dan pastikan setiap nilai dinamis melewati `escapeHtml` atau diganti DOM API.

**KP:**
- Mengonversi `x.md` berisi `<img src=x onerror=alert(1)>` **tidak** memicu `alert` (tes Playwright F3-06).
- Item riwayat berisi payload yang sama aman saat dibuka.
- Tidak ada permintaan ke `cdn.jsdelivr.net` (cek tab Network/Playwright `page.on('request')`).

#### F0-05 · Pindahkan konversi keluar dari event loop (REL-01, sementara)
**Berkas:** `backend/routers/convert.py`
**Langkah:**
```python
CONVERT_SEMAPHORE = asyncio.Semaphore(int(os.getenv("CONVERT_CONCURRENCY", "2")))

async with CONVERT_SEMAPHORE:
    result = await asyncio.to_thread(safe_convert, md, content, filename)
```
Solusi permanen berbasis *process pool* dikerjakan di F2-01.

**KP:** Selama konversi CSV 8,7 MB berjalan, `GET /api/health` < 100 ms (tes `tests/test_concurrency.py` dengan `httpx.AsyncClient` + `asyncio.gather`).

#### F0-06 · Pulihkan CI (QA-01)
**Berkas:** `backend/deps.py`, `backend/routers/convert.py`, `backend/app.py`
**Langkah:**
1. `ruff format backend/ tests/` lalu `ruff check --fix backend/ tests/`.
2. `deps.py:get_custom_markitdown`: deklarasikan `kwargs: dict[str, Any] = {}`.
3. Pin sementara `markitdown[all]==0.1.10` di `requirements.txt` sampai F3-01 selesai.
4. Tandai `test_convert_url` dan `test_rate_limit_url` dengan `@pytest.mark.network` dan tambahkan di `pyproject.toml`:
   ```toml
   [tool.pytest.ini_options]
   markers = ["network: requires outbound internet"]
   addopts = "-m 'not network'"
   ```

**KP:** Workflow `Test` hijau di PR Fase 0, baik job `lint` maupun `test`.

#### F0-07 · Rilis & verifikasi produksi
1. Gabungkan PR Fase 0, deploy ke Render, lalu jalankan skrip `scripts/smoke_security.sh` (Lampiran 10.2) terhadap domain produksi.
2. **Rotasi secret:** karena SEC-01 memungkinkan pembacaan berkas, anggap semua secret yang pernah ada di berkas/volume container produksi bocor. Rotasi `LLM_API_KEY` server (bila pernah diisi) dan periksa log akses Render untuk pola `%2e%2e`/`..%2f` sejak deploy pertama.

**KP:** Smoke test lulus di produksi dan catatan insiden (tanggal, jendela paparan, tindakan) dicatat di `docs/security/INCIDENT-2026-12.md`.

---

### Fase 1 — Pengerasan Keamanan

#### F1-01 · CORS ketat (SEC-06)
**Berkas:** `backend/app.py`, `backend/config.py`
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,   # default ["https://markitdown.my.id"]
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-LLM-API-Key", "X-LLM-Base-URL", "X-LLM-Model"],
    max_age=600,
)
```
**KP:** Preflight dari `https://evil.com` tidak menghasilkan header `access-control-allow-origin`.

#### F1-02 · Pinning IP koneksi (anti DNS rebinding) dan batas ukuran respons (SEC-02 lanjutan)
**Berkas:** `backend/security/url_guard.py`
**Langkah:**
1. Implementasikan `PinnedHTTPAdapter(HTTPAdapter)` yang, di `send()`, me-resolve host → memvalidasi → mengganti host URL dengan IP, lalu mengatur header `Host` serta `server_hostname`/SNI untuk HTTPS (melalui `poolmanager` `assert_hostname`/`server_hostname`). Alternatif yang lebih sederhana dan teruji: pakai library **`advocate`**. Status pemeliharaannya perlu diverifikasi dulu karena repositori tersebut jarang diperbarui. Bila tidak layak, pertahankan implementasi sendiri dengan tes.
2. Batas ukuran respons: bungkus `response.raw` agar `read()` melempar galat bila total byte melebihi `MAX_URL_RESPONSE_BYTES` (default 10 MB). Tolak lebih awal bila `Content-Length` melebihi batas.
3. **Pertahanan berlapis (infrastruktur):** bila di-*host* di VPS/Docker, tambahkan aturan egress yang memblokir RFC1918, `169.254.0.0/16`, dan `100.64.0.0/10` (iptables/`DOCKER-USER` chain). Dokumentasikan di `docs/DEPLOYMENT_VPS.md`.

**KP:** Tes dengan resolver yang menjawab IP publik pada panggilan pertama dan `127.0.0.1` pada panggilan kedua → ditolak. Respons 50 MB → galat `RESPONSE_TOO_LARGE`.

#### F1-03 · Skema galat terpadu & pesan aman (SEC-08, FE-01)
**Berkas:** `backend/errors.py` (baru), `backend/app.py`, `backend/routers/convert.py`, `backend/utils.py`
**Langkah:**
1. Definisikan skema:
   ```json
   {"error": {"code": "UNSUPPORTED_FORMAT", "message": "…", "request_id": "…"}}
   ```
   Kode yang dipakai: `NOT_FOUND`, `RATE_LIMITED`, `PAYLOAD_TOO_LARGE`, `TOO_MANY_FILES`, `UNSUPPORTED_FORMAT`, `CONVERSION_FAILED`, `PDF_UNREADABLE`, `UNSAFE_URL`, `URL_FETCH_FAILED`, `URL_TIMEOUT`, `INVALID_LLM_CONFIG`, `OCR_UNAVAILABLE`, `VALIDATION_ERROR`, `INTERNAL_ERROR`.
2. Handler untuk `HTTPException`, `RequestValidationError`, dan `Exception`. Handler `Exception` mencatat `log.exception(...)` dengan `request_id` dan **tidak** menyertakan `str(exc)` di respons.
3. Hasil per berkas: `error` menjadi objek `{code, message}`. Pesan aman berasal dari tabel terjemahan kode, bukan `str(e)`.
4. Middleware `request_id`: baca `X-Request-ID` atau buat UUID4, simpan di `contextvars`, lalu kembalikan di header respons.

**KP:** Tidak ada respons API yang memuat `Traceback`, `HTTPConnectionPool`, path absolut, maupun nama host internal. Ini diuji dengan tes parametris atas semua kode galat.

#### F1-04 · Kebijakan API key di frontend (SEC-09)
**Berkas:** `frontend/js/app.js`, `frontend/index.html`, `frontend/js/i18n.js`
**Langkah:**
1. Simpan kunci di `sessionStorage` secara default. Sediakan kotak centang `#llmRemember` untuk menyimpan ke `localStorage`, dan tombol `#llmClear` untuk menghapus dari keduanya.
2. Migrasi: saat dimuat, bila `markitdown-llm-key` ada di `localStorage` dan `remember` belum disetel, pindahkan ke `sessionStorage`, hapus dari `localStorage`, dan tampilkan toast satu kali.
3. Input: `autocomplete="off"`, `spellcheck="false"`.
4. Revisi teks `advanced.description` di 5 bahasa: "Kunci dikirim ke server kami hanya untuk diteruskan ke penyedia LLM yang Anda pilih dan tidak disimpan di server."

**KP:** Setelah menutup tab, kunci hilang (kecuali opsi "ingat" dicentang).

#### F1-05 · Header keamanan & CSP (SEC-07)
**Berkas:** `backend/middleware/security_headers.py` (baru)
```python
CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "   # sementara; hapus setelah F4-08
    "font-src 'self'; "                    # setelah font di-self-host (F5-06)
    "img-src 'self' data: blob:; "          # gambar eksternal diblokir (FE-08)
    "connect-src 'self'; "
    "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
)
HEADERS = {
    "Content-Security-Policy": CSP,
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}
# HSTS hanya bila HTTPS terminasi di depan & domain siap:
# "Strict-Transport-Security": "max-age=31536000; includeSubDomains"
```
**Langkah:**
1. Pindahkan inline `style="..."` di `app.js:145,561` ke kelas CSS.
2. Skrip JSON-LD (`type="application/ld+json"`) tidak dieksekusi sehingga tidak terdampak `script-src`.
3. Terapkan CSP dulu dalam mode `Content-Security-Policy-Report-Only` selama 3–7 hari, pantau pelanggarannya, lalu tegakkan.

**KP:** Pemindaian `curl -I /` menampilkan semua header dan konsol browser bersih dari pelanggaran CSP (tes Playwright).

#### F1-06 · Kurangi permukaan informasi (SEC-10)
- `FastAPI(docs_url=None, redoc_url=None, openapi_url=None)` bila `settings.expose_docs` bernilai `False` (default di produksi).
- `/api/health` → `{"status": "ok"}`.
- `/api/info` → `{"version", "limits": {...}, "formats": [...], "ocr": {"server_enabled": bool, "user_key_supported": bool}}` tanpa nama model server.

#### F1-07 · Sanitasi nama berkas diperkuat (SEC-11)
```python
import unicodedata

def sanitize_filename(filename: str, max_len: int = 200) -> str:
    name = unicodedata.normalize("NFKC", filename).replace("\\", "/")
    name = os.path.basename(name)
    name = "".join(ch for ch in name if unicodedata.category(ch) not in ("Cc", "Cf"))
    name = re.sub(r'[<>:"/\\|?*]', "", name).strip().strip(".")
    return name[:max_len] or "unnamed_file"
```
**KP:** Tes parametris: `..`, `.`, `a‮gpj.exe`, nama 1.000 karakter, `CON`, dan string kosong.

---

### Fase 2 — Kinerja & Keandalan

#### F2-01 · Eksekusi konversi terisolasi dengan batas waktu nyata (REL-01, REL-02)
**Berkas:** `backend/worker.py` (baru), `backend/routers/convert.py`, `backend/deps.py`
**Pilihan pendekatan:**

| Opsi | Kelebihan | Kekurangan | Rekomendasi |
|---|---|---|---|
| A. `asyncio.to_thread` + semaphore (sudah di F0-05) | Sederhana | Tidak bisa membunuh konversi yang macet; GIL membatasi paralelisme | Sementara |
| B. `concurrent.futures.ProcessPoolExecutor(max_tasks_per_child=…)` | Bawaan stdlib (Python ≥ 3.11), isolasi memori | Timeout tidak membunuh proses; pool bisa macet oleh satu tugas | Cukup |
| C. `pebble.ProcessPool` dengan `schedule(..., timeout=…)` | Tugas yang melewati timeout dibunuh dan worker diganti | Dependensi tambahan | **Direkomendasikan** |
| D. Antrean tugas (Celery/RQ + Redis) | Skala horizontal, retry | Kompleksitas & biaya infrastruktur | Hanya bila trafik menuntut |

**Langkah (opsi C):**
1. Worker menginisialisasi `MarkItDown` sendiri lewat `initializer` (instans tidak dikirim lintas proses).
2. `pool = ProcessPool(max_workers=settings.convert_workers, max_tasks=50, initializer=init_worker)`.
3. Di router: `future = pool.schedule(convert_bytes, args=(content, filename, llm_cfg), timeout=settings.convert_timeout)` lalu `await asyncio.wrap_future(future)`. Tangani `TimeoutError` → kode `CONVERSION_TIMEOUT`.
4. Konversi URL juga dijalankan di pool, dengan batas waktu total = `REQUEST_TIMEOUT`.
5. Matikan pool di `lifespan` (`pool.close(); pool.join()`).
6. Opsional: batasi memori per worker dengan `resource.setrlimit(RLIMIT_AS, …)` di `initializer` (khusus Linux).

**KP:**
- Berkas yang membuat parser berputar > `CONVERT_TIMEOUT` → respons `CONVERSION_TIMEOUT` dalam ≤ timeout + 1 dtk, dan worker diganti (PID berubah).
- 20 konversi paralel tidak menaikkan latensi `/api/health` di atas 100 ms (p95).

#### F2-02 · Batas ukuran yang ditegakkan sejak awal (REL-03)
**Berkas:** `backend/middleware/body_limit.py` (baru), `backend/routers/convert.py`, `backend/config.py`
**Langkah:**
1. Middleware ASGI menolak `Content-Length` > `MAX_REQUEST_BYTES` dengan `413`, dan juga menghitung byte *streaming* bila `Content-Length` tidak ada (chunked).
2. Usulan default (dapat diubah via env):

   | Variabel | Lama | Usulan |
   |---|---|---|
   | `MAX_FILE_SIZE` | 50 MB | 20 MB |
   | `MAX_REQUEST_BYTES` (baru) | — | 60 MB |
   | `MAX_FILES_PER_BATCH` | 10 | 10 |
   | `MAX_ZIP_ITEMS` (baru) | — | 50 |
   | `MAX_ZIP_TOTAL_CHARS` (baru) | — | 20.000.000 |
   | `MAX_URL_RESPONSE_BYTES` (baru) | — | 10 MB |

3. Baca unggahan per 1 MB dan hentikan bila melebihi batas, sebelum seluruh berkas dibaca ke memori:
   ```python
   async def read_limited(upload: UploadFile, limit: int) -> bytes:
       buf = bytearray()
       while chunk := await upload.read(1024 * 1024):
           buf += chunk
           if len(buf) > limit:
               raise PayloadTooLarge(upload.filename)
       return bytes(buf)
   ```
4. Konfigurasikan markitdown secara eksplisit:
   ```python
   from markitdown import ArchiveLimits, PdfLimits  # verifikasi jalur impor publik di versi yang di-pin
   MarkItDown(
       requests_session=SafeSession(),
       archive_limits=ArchiveLimits(max_member_bytes=16 << 20, max_total_bytes=64 << 20),
       pdf_limits=PdfLimits(max_input_bytes=settings.max_file_size, max_total_chars=2_000_000),
   )
   ```
5. Validasi Pydantic untuk ZIP: `files: conlist(DownloadZipItem, min_length=1, max_length=50)` dan `markdown: constr(max_length=…)`.

**KP:** Unggahan 61 MB → `413` tanpa lonjakan RSS > 80 MB (diukur dengan `psutil` di tes integrasi bertanda `slow`). ZIP 51 item → `422`.

#### F2-03 · Fallback PDF yang terkendali (REL-03, REL-07)
**Berkas:** `backend/utils.py` → dipecah menjadi `backend/conversion/pdf_fallback.py`
**Langkah:**
1. Fallback hanya dijalankan bila galat primer termasuk kelas parser (`PDFSyntaxError`, `PSEOF`, `PDFException`, `FileConversionException` dengan penyebab tersebut). Jangan jalankan untuk galat limit/timeout/`MemoryError`.
2. Terapkan batas halaman (`MAX_PDF_PAGES`, default 300) dan batas karakter yang sama di pdfplumber/pypdfium2.
3. Untuk PDF terenkripsi, deteksi lebih awal (`pypdfium2` → `PdfiumError` kode password) dan kembalikan `PDF_ENCRYPTED`.
4. pypdfium2: tutup `doc`/`page`/`textpage` secara eksplisit (`.close()`) untuk mencegah kebocoran memori native.
5. Gabungkan tabel pdfplumber di posisi halaman yang benar. Saat ini tabel ditambahkan setelah teks halaman sehingga isi teks terduplikasi; perlu diverifikasi dengan fixture.

**KP:** Tes dengan fixture PDF rusak (`tests/test_files/broken_header.pdf`), terenkripsi, dan hasil pindaian (tanpa teks), masing-masing menghasilkan kode galat yang tepat.

#### F2-04 · Rate limiting yang benar (REL-04)
**Berkas:** `backend/ratelimit.py` (baru), `Dockerfile`, `backend/app.py`
**Langkah:**
1. Uvicorn: `--proxy-headers --forwarded-allow-ips="${FORWARDED_ALLOW_IPS:-127.0.0.1}"`. Untuk Render, verifikasi dulu rentang IP proxy-nya. Bila tidak dapat dipastikan, baca `X-Forwarded-For` paling kanan yang tepercaya di middleware sendiri, dengan konfigurasi jumlah hop (`TRUSTED_PROXY_HOPS=1`).
2. Pilih **satu** implementasi:
   - **Rekomendasi:** `slowapi` (sudah dideklarasikan) dengan `key_func` berbasis IP klien yang benar dan `storage_uri` dari env (`memory://` default, `redis://…` bila multi-instance).
   - Alternatif: pertahankan middleware sendiri, tetapi tambahkan pembersihan periodik (hapus kunci kosong) dan `asyncio.Lock`.
3. Bobot per berkas: endpoint `file` dibatasi juga dengan `RATE_LIMIT_FILES_PER_WINDOW` (default 60 berkas/menit/IP).
4. Respons 429 memakai skema galat F1-03 + header `Retry-After`.

**KP:** Dua klien dengan `X-Forwarded-For` berbeda (lewat proxy tepercaya) mendapat kuota terpisah. Klien yang memalsukan `X-Forwarded-For` tanpa melewati proxy tepercaya tidak dapat mengganti identitasnya. Memori `_request_log`/storage tidak tumbuh setelah 10.000 IP unik + 2 jendela.

#### F2-05 · OCR & API key pengguna yang andal (REL-05, REL-06)
**Berkas:** `Dockerfile`, `backend/deps.py`, `backend/routers/convert.py`, `frontend/js/app.js`
**Langkah:**
1. Dockerfile:
   ```dockerfile
   ARG INSTALL_OCR=false
   COPY backend/requirements*.txt ./
   RUN pip install --user --no-cache-dir -r requirements.txt \
    && if [ "$INSTALL_OCR" = "true" ]; then pip install --user --no-cache-dir -r requirements-ocr.txt; fi
   ```
2. `deps.ocr_available()` → `importlib.util.find_spec("openai") is not None` (dan `markitdown_ocr` bila diperlukan).
3. Bila header kunci dikirim tetapi `ocr_available()` bernilai `False` → `501 OCR_UNAVAILABLE`. Frontend menyembunyikan panel Advanced Options berdasarkan `/api/info`.
4. Cache instans per konfigurasi (`TTLCache`, kunci = `sha256(api_key + base_url + model)`), dan jangan pernah mencatat kunci di log. Tambahkan filter logging yang menyamarkan pola `sk-…`.
5. Verifikasi bahwa paket `markitdown-ocr` memang ada di PyPI dengan API plugin yang diharapkan. Bila tidak, gunakan dukungan `llm_client` bawaan `ImageConverter`/`PptxConverter` markitdown dan perbarui `requirements-ocr.txt`.

**KP:** Image `INSTALL_OCR=false` + header kunci → `501`. Image `INSTALL_OCR=true` + klien OpenAI yang di-*mock* → deskripsi gambar muncul di Markdown.

#### F2-06 · Perbaikan ZIP (REL-09)
- De-duplikasi nama (`a.md`, `a (2).md`, `a (3).md`), `400` untuk daftar kosong, dan nama ZIP berstempel waktu (`converted_YYYYmmdd-HHMMSS.zip`).

#### F2-07 · Konfigurasi terpusat (QA-04, QA-05)
**Berkas:** `backend/config.py`
```python
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_version: str = "0.2.0"
    environment: str = "production"
    allowed_origins: list[str] = ["https://markitdown.my.id"]
    expose_docs: bool = False
    max_file_size: int = 20 * 1024 * 1024
    max_request_bytes: int = 60 * 1024 * 1024
    max_files_per_batch: int = 10
    convert_workers: int = 2
    convert_timeout: int = 60
    request_timeout: int = 30
    llm_default_model: str = "gpt-4o"
    llm_base_url_allowlist: list[str] = ["api.openai.com"]
    # … rate limit, OCR, dll.

@lru_cache
def get_settings() -> Settings:
    return Settings()
```
Tambahkan `pydantic-settings` ke dependensi, dan biarkan frontend membaca batas dari `/api/info`, bukan konstanta keras.

---

### Fase 3 — Pengujian & CI/CD

#### F3-01 · Manajemen dependensi deterministik (QA-02, QA-03)
**Langkah:**
1. Buat `backend/requirements.in` dengan rentang yang disengaja:
   ```
   markitdown[pdf,docx,pptx,xlsx,xls,outlook]==0.1.10
   fastapi==<x>
   uvicorn[standard]==<x>
   python-multipart==<x>
   pydantic-settings==<x>
   pdfplumber==<x>
   pypdfium2==<x>
   pebble==<x>
   slowapi==<x>   # bila dipilih di F2-04
   ```
   Keputusan perlu diambil soal `audio-transcription` dan `youtube-transcription` (lihat DOC-01). Rekomendasinya: **tidak** dipasang kecuali ada kebutuhan dan pengungkapan privasinya jelas.
2. Kompilasi: `uv pip compile backend/requirements.in -o backend/requirements.txt --generate-hashes` (atau `pip-compile`). Lakukan hal yang sama untuk `requirements-dev.in` (pytest, pytest-httpserver, pytest-cov, ruff, mypy, httpx, pip-audit) dan `requirements-ocr.in`.
3. Instal dengan `pip install --require-hashes -r …` di Dockerfile dan CI.
4. Tambahkan `.github/dependabot.yml` untuk `pip` (mingguan), `github-actions` (bulanan), dan `npm`/vendor (manual, karena berkas di-*vendor*).

**KP:** Dua build berturut-turut dengan selisih seminggu menghasilkan `pip freeze` identik.

#### F3-02 · Perluasan test suite
**Struktur baru:**
```
tests/
  conftest.py              # fixture app, client, settings override, resolver mock, reset rate limiter
  unit/
    test_url_guard.py      # ≥ 25 kasus SSRF (semua baris tabel SEC-02 + IPv6 + redirect)
    test_sanitize.py
    test_pdf_fallback.py
    test_errors.py
  integration/
    test_convert_formats.py   # pakai SEMUA tests/test_files/*
    test_convert_url.py       # pytest-httpserver, tanpa internet
    test_zip.py
    test_limits.py            # 413, batas batch, batas ZIP
    test_ratelimit.py         # pakai settings override: limit=3, window=1
    test_security_headers.py
    test_static.py            # traversal, MIME, 404 API
    test_llm_headers.py       # OpenAI di-mock
  e2e/
    test_ui.py                # Playwright (lihat F3-06)
  test_files/
    broken_header.pdf, encrypted.pdf, scanned.pdf, xss.md, …
```
**Langkah kunci:**
- `conftest.py` menyediakan fixture `reset_state` (autouse) yang mengosongkan storage rate limiter dan `get_settings.cache_clear()`.
- Tes format: untuk setiap `sample.*`, pastikan `error is None` dan Markdown memuat penanda konten yang diketahui (mis. judul dokumen sampel), bukan sekadar *non-empty*.
- Tes konkurensi (F0-05/F2-01) menggunakan `httpx.AsyncClient(transport=ASGITransport(app))`.

**KP:** Coverage baris `backend/` ≥ 85% (`pytest --cov=backend --cov-fail-under=85`), tidak ada tes yang memerlukan internet, dan durasi suite < 60 dtk.

#### F3-03 · Pipeline CI yang diperluas
**Berkas:** `.github/workflows/test.yml` → dipecah menjadi `ci.yml`
**Job:**
1. `lint`: ruff format/check, mypy (`--strict` bertahap per modul baru), dan `eslint` + `prettier --check` untuk `frontend/js` (konfigurasi minimal; tanpa bundler).
2. `test`: matriks Python `3.12` dan `3.13`, dengan `pytest --cov`, unggah laporan coverage sebagai artefak.
3. `security`: `pip-audit -r backend/requirements.txt` dan `bandit -r backend -ll`, plus `gitleaks` untuk secret.
4. `docker`: `docker build` + jalankan container + `scripts/smoke_security.sh http://localhost:8000` + `trivy image` (gagal pada `CRITICAL`).
5. `e2e`: Playwright (F3-06) terhadap container dari job `docker`.

Tambahan:
- `concurrency: { group: ci-${{ github.ref }}, cancel-in-progress: true }`.
- `permissions: contents: read` (prinsip hak minimum).
- Pin action ke SHA commit (mis. `actions/checkout@<sha> # v4`).

**KP:** Semua job hijau di PR Fase 3, dan *branch protection* `main` mewajibkan `lint`, `test`, `security`, `docker`.

#### F3-04 · Pre-commit
**Berkas:** `.pre-commit-config.yaml`. Hook yang dipasang: `ruff` (format + check), `mypy` (opsional, lokal), `end-of-file-fixer`, `trailing-whitespace`, `check-added-large-files --maxkb=600`, `gitleaks`.

#### F3-05 · Proses rilis
- Versi semantik dari satu sumber (`backend/__init__.py: __version__`), `CHANGELOG.md` (format *Keep a Changelog*), tag git `vX.Y.Z`, dan deploy Render hanya dari tag/`main` yang hijau.

#### F3-06 · Tes end-to-end frontend (Playwright)
**Skenario minimal:**
1. Unggah `sample.docx` → tab hasil ✅ → pratinjau memuat heading yang diharapkan.
2. Unggah `xss.md` → tidak ada dialog `alert`, dan tidak ada elemen `img[onerror]` di DOM pratinjau.
3. Konversi URL ke `pytest-httpserver` lokal (dengan override resolver di mode tes).
4. 429 → toast menampilkan pesan rate limit yang diterjemahkan.
5. Riwayat: konversi URL tersimpan, membuka item tidak menambah entri, dan kuota penuh tidak memunculkan "Invalid response".
6. Bahasa Arab → `html[dir="rtl"]`.
7. Navigasi keyboard: `Tab` ke drop zone lalu `Enter` membuka pemilih berkas.
8. Audit aksesibilitas otomatis `@axe-core/playwright`: 0 pelanggaran *serious*/*critical*.

---

### Fase 4 — Frontend, UX & Aksesibilitas

#### F4-01 · Penanganan galat terpadu di klien (FE-01)
- Buat fungsi `parseApiError(xhrOrResponse)` yang memahami skema F1-03 dan memetakan `code` → kunci i18n `error.<CODE>`, dengan fallback ke `message`. Fungsi ini dipakai di unggah, URL, dan ZIP.

#### F4-02 · Perbaikan riwayat (FE-02)
**Langkah:**
1. Pisahkan `renderResults({ save: true|false })`. Pembukaan dari riwayat memanggil `save: false`.
2. Entri URL: `filename = title || hostname + pathname` (disanitasi), ditambah `source: 'url'` dan `url`.
3. `saveToHistory` dibungkus `try/catch` `QuotaExceededError`: buang entri tertua lalu coba ulang hingga muat. Bila tetap gagal, tampilkan toast `history.quotaFull`.
4. Batasi ukuran per entri (mis. 500 KB). Bila lebih besar, simpan metadata saja dengan tanda "konten terlalu besar untuk riwayat".
5. Pertimbangkan migrasi ke IndexedDB (kuota jauh lebih besar). Opsional untuk fase ini.

#### F4-03 · Nama unduhan & status berkas (FE-03, FE-04)
- Hasil URL diunduh dengan nama `slugify(title || hostname)` + `.md`.
- Nonaktifkan `.file-remove` selama `state.isConverting`, dan petakan status berdasarkan `filename` + indeks asal yang disimpan di `data-file-id` (UUID), bukan posisi DOM.

#### F4-04 · Kelengkapan i18n (FE-05)
- Tambahkan kunci: `editor.stats`, `file.remove`, `preview.error`, `ocr.badge`, `theme.dark`, `theme.light`, `history.quotaFull`, dan `error.<CODE>` untuk semua kode di F1-03.
- `I18N.t`: ganti `text.replace('{'+k+'}', …)` dengan `text.split('{'+k+'}').join(String(vars[k]))` (ganti semua kemunculan).
- Skrip uji (`scripts/check_i18n.js` atau tes Python yang mem-*parse* berkas) memastikan setiap kunci memiliki 5 bahasa.

#### F4-05 · Dukungan RTL (FE-06)
- `syncHtmlLang`: `document.documentElement.dir = (code === 'ar') ? 'rtl' : 'ltr'`.
- CSS: ganti `margin-left/right`, `padding-left/right`, `left/right` dengan *logical properties* (`margin-inline-start`, `inset-inline-end`, dsb.). Tambahkan pengecualian `[dir="rtl"] .editor-textarea { direction: ltr; }` agar kode Markdown tetap LTR.
- Verifikasi visual dengan screenshot Playwright di 375 px dan 1280 px.

#### F4-06 · Aksesibilitas (FE-07)
| Masalah | Perbaikan | Kriteria WCAG |
|---|---|---|
| Drop zone tidak bisa diakses keyboard | `role="button" tabindex="0" aria-describedby="dropHint"`, handler `keydown` Enter/Space → `fileInput.click()` | 2.1.1 |
| Toast tidak diumumkan | `#toastContainer` `role="status" aria-live="polite"`; galat memakai `role="alert"` | 4.1.3 |
| Tab tidak lengkap | `aria-controls`, `id` panel + `role="tabpanel"` + `aria-labelledby`, navigasi ←/→/Home/End, *roving tabindex*; tab hasil diberi pola yang sama | 4.1.2 |
| Animasi | `@media (prefers-reduced-motion: reduce) { *{animation:none!important;transition:none!important} }` | 2.3.3 |
| Pintasan bentrok | Ganti Copy menjadi `Ctrl/⌘+Alt+C`, atau aktifkan hanya saat fokus di area editor; tampilkan daftar pintasan di dialog `?` | 2.1.4 |
| `navigator.platform` | `navigator.userAgentData?.platform ?? navigator.platform` | — |
| Overlay loading | `aria-busy="true"` pada `main` selama konversi, fokus dikembalikan ke tombol setelahnya | 2.4.3 |

Tambahkan pengecekan kontras warna untuk tema terang dan gelap (axe).

#### F4-07 · Privasi pratinjau (FE-08)
- Hook DOMPurify `uponSanitizeElement`: untuk `<img>` dengan `src` eksternal, ganti dengan placeholder "Gambar eksternal diblokir — klik untuk memuat". Tambahkan toggle di toolbar. Default: diblokir (selaras dengan CSP `img-src 'self' data: blob:`).

#### F4-08 · Kebersihan kode frontend
- Seragamkan gaya (`const`/`let` dan *arrow function* konsisten, bukan campuran `var`).
- Pecah `app.js` (772 baris) menjadi modul ES (`<script type="module">`): `api.js`, `history.js`, `preview.js`, `ui/tabs.js`, `ui/toast.js`, `shortcuts.js`. Tidak perlu bundler.
- Hilangkan seluruh atribut `style` inline agar `style-src 'unsafe-inline'` dapat dihapus dari CSP.

---

### Fase 5 — Infrastruktur, Dokumentasi & Tata Kelola

#### F5-01 · `.dockerignore` (OPS-01)
- Hapus baris `.dockerignore` dari `.gitignore`, lalu commit `.dockerignore`:
  ```
  .git
  .github
  .venv
  venv
  **/__pycache__
  **/*.pyc
  .pytest_cache
  .ruff_cache
  .mypy_cache
  tests
  docs
  draft
  .env
  .env.*
  *.md
  !frontend/**/*.md
  ```

#### F5-02 · Dockerfile produksi (OPS-02)
```dockerfile
# syntax=docker/dockerfile:1.7
FROM python:3.12-slim@sha256:<digest> AS builder
WORKDIR /build
ARG INSTALL_OCR=false
COPY backend/requirements*.txt ./
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir --require-hashes -r requirements.txt \
 && if [ "$INSTALL_OCR" = "true" ]; then /opt/venv/bin/pip install --no-cache-dir --require-hashes -r requirements-ocr.txt; fi

FROM python:3.12-slim@sha256:<digest>
RUN groupadd -r app && useradd -r -g app -d /app -s /usr/sbin/nologin app
COPY --from=builder /opt/venv /opt/venv
WORKDIR /app
COPY --chown=app:app backend/ backend/
COPY --chown=app:app frontend/ frontend/
ENV PATH=/opt/venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    FORWARDED_ALLOW_IPS=127.0.0.1 PORT=8000
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request,os;urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"8000\")}/api/health',timeout=3)" || exit 1
CMD ["sh", "-c", "exec uvicorn backend.app:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips=${FORWARDED_ALLOW_IPS} --timeout-keep-alive 5 --limit-concurrency 100"]
```
**Catatan:**
- Verifikasi apakah `gcc` dibutuhkan. Bila semua dependensi tersedia sebagai wheel `manylinux`, hilangkan dari builder.
- Root filesystem *read-only* di runtime (`--read-only` + `tmpfs /tmp`) bila platform mendukung.

**KP:** Image < 600 MB tanpa OCR (ukur sebelum/sesudah), `trivy` tanpa temuan CRITICAL, dan container berjalan sebagai non-root (`docker exec … id`).

#### F5-03 · Compose dev vs prod (OPS-03)
- `compose.yaml` (prod-like: tanpa bind mount, tanpa `--reload`, `read_only: true`, `mem_limit`, `cpus`) dan `compose.dev.yaml` (override: bind mount + `--reload`). Perbarui README.

#### F5-04 · Blueprint Render (OPS-04)
- Ganti `repo` dengan URL yang benar atau hapus kunci `repo` (Blueprint di repo itu sendiri tidak memerlukannya; konfirmasi di dokumentasi Render saat implementasi).
- Gunakan `runtime: docker` (verifikasi), `LLM_API_KEY` dengan `sync: false`, `plan`/`region` eksplisit, `FORWARDED_ALLOW_IPS` sesuai Render, `ALLOWED_ORIGINS`, dan `EXPOSE_DOCS=false`.
- Tulis ulang `docs/DEPLOYMENT.md` agar identik dengan berkas yang ada.

#### F5-05 · Observabilitas (OPS-05)
- Log JSON (`python-json-logger` atau `structlog`) yang memuat `request_id`, `path`, `status`, `duration_ms`, `format`, `size_bytes`, `error_code`, **tanpa** isi dokumen, nama berkas lengkap, maupun header `X-LLM-*`.
- Endpoint `/metrics` Prometheus (`prometheus-fastapi-instrumentator`) yang dilindungi token atau hanya untuk jaringan internal.
- Opsional: Sentry dengan `send_default_pii=False` dan filter `before_send` yang membuang body/headers.

#### F5-06 · Kejujuran privasi & kepatuhan (DOC-01)
**Langkah:**
1. Halaman `frontend/privacy.html` (5 bahasa atau minimal EN/ID) yang menjelaskan:
   - pemrosesan di memori;
   - pihak ketiga (Google Speech untuk audio bila diaktifkan, penyedia LLM pilihan pengguna, Google Fonts → diganti *self-host*);
   - log server (apa yang dicatat dan berapa lama disimpan);
   - kontak.
2. Revisi README, `llms.txt`, `SECURITY.md`, dan FAQ JSON-LD agar konsisten dengan halaman tersebut.
3. *Self-host* font Inter/Fira Code (`frontend/fonts/*.woff2`, subset Latin + Latin-ext; untuk Arab/Jepang/Cina gunakan font sistem) lalu hapus `preconnect` ke Google.
4. Keputusan produk: nonaktifkan konverter audio (tidak memasang extras `audio-transcription`) **atau** tampilkan peringatan sebelum unggah audio.

#### F5-07 · Pembersihan dokumentasi (DOC-02)
| Berkas | Tindakan |
|---|---|
| `docs/AGENTS.md`, `docs/TASK_INSTRUCTIONS.md`, `docs/# MarkItDown … .prompt.md` | Hapus (0 byte), atau isi bila memang dibutuhkan untuk agen AI; nama berkas tanpa `#`/spasi |
| `docs/DEPLOYMENT_VPS.md` | Isi: Nginx/Caddy reverse proxy, `client_max_body_size`, systemd/Docker, egress firewall (F1-02), TLS |
| `docs/ARCHITECTURE.md` | Perbarui struktur direktori, alur pool worker, diagram keamanan (validator URL, CSP) |
| `docs/SECURITY.md` | Tambahkan *threat model* ringkas, kebijakan pelaporan (email/`security.txt`), SLA respons, daftar kontrol aktual |
| `docs/TESTING.md` | Perintah lintas OS, struktur tes baru, cara menjalankan e2e & tes `network` |
| `README.md` | Perbaiki instruksi instalasi (`pip install -r backend/requirements-dev.txt`), URL clone, badge CI, tabel variabel env lengkap |
| `docs/devplan.md`, `docs/devlog.md`, `docs/implementation_plan.md` | Gabungkan menjadi `CHANGELOG.md` + `docs/ROADMAP.md`; arsipkan sisanya |
| `frontend/.well-known/security.txt` | Baru (RFC 9116) |

#### F5-08 · Aset gambar & SEO (DOC-03, DOC-04)
- Buat ulang aset dengan format dan ukuran yang benar: `favicon.ico` (16/32/48), `favicon.svg`, `icon-180.png` (PNG 180×180, ≤ 20 KB), `og-banner.png` atau `.jpg` 1200×630 (≤ 200 KB). Perbarui referensi di `index.html`.
- `sitemap.xml`: `lastmod` diisi otomatis saat build/rilis (skrip kecil di CI) atau dihapus.
- Tinjau ulang keputusan `ai.txt` "Allow: Training" dan `Bytespider` bersama pemilik produk.
- Hapus `<meta name="keywords">`. Tambahkan `hreflang` hanya bila ada URL per bahasa (saat ini bahasa berbasis `localStorage`, jadi mesin pencari hanya melihat EN).

#### F5-09 · Tata kelola repositori
- *Branch protection* `main`: wajib PR, 1 review, status check hijau, dan larang *force push*.
- Template PR (`.github/pull_request_template.md`) dengan checklist keamanan (input baru divalidasi? `innerHTML` baru? dependensi baru di-pin?).
- `CODEOWNERS`, aktifkan GitHub *secret scanning* dan *Dependabot alerts*.

---

## 7. Jadwal, Estimasi Upaya & Dependensi

Estimasi untuk satu pengembang penuh waktu yang familier dengan Python/JS. Rentang mencakup waktu tinjauan dan perbaikan setelah review.

| Fase | Isi | Estimasi | Prasyarat | Minggu target |
|---|---|---|---|---|
| 0 | Hotfix: traversal, SSRF ×2, XSS, event loop, CI | 1–1,5 hari | — | M1 (hari 1–2) |
| 1 | CORS, DNS pinning, skema galat, API key, CSP, info surface, nama berkas | 3–4 hari | F0 | M1–M2 |
| 2 | Process pool, batas ukuran, fallback PDF, rate limit, OCR, ZIP, config | 4–5 hari | F0; F2-07 sebaiknya sebelum F2-02/F2-04 | M2–M3 |
| 3 | Lockfile, test suite, CI diperluas, pre-commit, rilis, e2e | 3–4 hari | F0 (CI hijau); e2e setelah F4 parsial | M3 (bisa paralel dengan F2) |
| 4 | Galat klien, riwayat, i18n, RTL, a11y, privasi pratinjau, modularisasi | 3–4 hari | F1-03 (skema galat) | M3–M4 |
| 5 | Docker, compose, Render, observabilitas, privasi, docs, aset, tata kelola | 3–3,5 hari | F2-05 (OCR build-arg) | M4 |
| **Total** | | **±17–22 hari kerja** | | **±4 minggu** |

**Graf dependensi kritis:**
```
F0-01..F0-06 ──► F0-07 (rilis + rotasi secret)
      │
      ├─► F1-03 (skema galat) ──► F4-01 ──► F3-06 (e2e)
      ├─► F2-07 (config) ──► F2-02, F2-04, F1-01
      ├─► F2-01 (process pool) ──► F2-05 (OCR cache per worker)
      └─► F3-01 (lockfile) ──► F5-02 (Dockerfile --require-hashes)
F1-05 (CSP report-only) ──► F4-08 (hapus inline style) ──► F1-05 (enforce)
F5-06 (self-host font) ──► F1-05 (font-src 'self')
```

---

## 8. Matriks Ketertelusuran Temuan → Tugas

| Temuan | Keparahan | Tugas | Tes verifikasi |
|---|---|---|---|
| SEC-01 | Kritis | F0-01 | `integration/test_static.py` |
| SEC-02 | Kritis | F0-02, F1-02 | `unit/test_url_guard.py` |
| SEC-03 | Kritis | F0-03 | `integration/test_llm_headers.py` |
| SEC-04 | Tinggi | F0-04, F4-02, F4-07 | `e2e/test_ui.py::test_xss_*` |
| SEC-05 | Tinggi | F0-04 | e2e: tidak ada request CDN |
| SEC-06 | Sedang | F1-01 | `integration/test_security_headers.py::test_cors` |
| SEC-07 | Sedang | F1-05 | `integration/test_security_headers.py` |
| SEC-08 | Sedang | F1-03 | `unit/test_errors.py` |
| SEC-09 | Sedang | F1-04 | e2e: penyimpanan kunci |
| SEC-10 | Rendah | F1-06 | `integration/test_static.py::test_docs_disabled` |
| SEC-11 | Rendah | F1-07 | `unit/test_sanitize.py` |
| REL-01 | Tinggi | F0-05, F2-01 | `integration/test_concurrency.py` |
| REL-02 | Tinggi | F0-02 (timeout), F2-01 | `integration/test_convert_url.py::test_slow_upstream` |
| REL-03 | Tinggi | F2-02, F2-03 | `integration/test_limits.py` |
| REL-04 | Tinggi | F2-04 | `integration/test_ratelimit.py` |
| REL-05 | Tinggi | F2-05 | `integration/test_llm_headers.py::test_ocr_unavailable` |
| REL-06 | Sedang | F2-05 | unit: cache hit |
| REL-07 | Sedang | F2-03 | `unit/test_pdf_fallback.py` |
| REL-08 | Sedang | F0-01 | `integration/test_static.py::test_api_404` |
| REL-09 | Rendah | F2-06 | `integration/test_zip.py` |
| QA-01 | Tinggi | F0-06, F3-03, F3-04 | CI hijau |
| QA-02 | Tinggi | F3-01 | build reprodusibel |
| QA-03 | Rendah | F3-01 | — |
| QA-04 | Rendah | F2-07 | — |
| QA-05 | Rendah | F2-07 | tes memakai override settings |
| QA-06 | Rendah | F1-06 | — |
| TEST-01 | Sedang | F0-06, F3-02 | suite lulus tanpa internet |
| TEST-02 | Sedang | F3-02 | `integration/test_convert_formats.py` |
| TEST-03 | Rendah | F3-02 | fixture `reset_state` |
| TEST-04 | Sedang | F3-02, F3-03, F3-06 | coverage ≥ 85% |
| FE-01 | Sedang | F1-03, F4-01 | e2e 429 |
| FE-02 | Sedang | F4-02 | e2e riwayat |
| FE-03 | Rendah | F4-03 | e2e unduh URL |
| FE-04 | Rendah | F4-03 | e2e hapus saat konversi |
| FE-05 | Rendah | F4-04 | skrip cek i18n |
| FE-06 | Sedang | F4-05 | e2e `dir=rtl` + screenshot |
| FE-07 | Sedang | F4-06 | axe-core |
| FE-08 | Rendah | F4-07, F1-05 | e2e gambar eksternal |
| OPS-01 | Sedang | F5-01 | ukuran build context |
| OPS-02 | Sedang | F5-02 | job `docker` + trivy |
| OPS-03 | Rendah | F5-03 | — |
| OPS-04 | Sedang | F5-04 | deploy Blueprint di Render staging |
| OPS-05 | Rendah | F5-05 | log memuat `request_id` |
| DOC-01 | Tinggi | F5-06 | tinjauan manual |
| DOC-02 | Sedang | F5-07 | tinjauan manual |
| DOC-03 | Rendah | F5-08 | `file frontend/img/*` |
| DOC-04 | Rendah | F5-08 | keputusan produk tercatat |

**Rekapitulasi:** total **47 temuan** dalam 7 kategori.

| Keparahan | Jumlah | ID |
|---|:-:|---|
| Kritis | 3 | SEC-01, SEC-02, SEC-03 |
| Tinggi | 10 | SEC-04, SEC-05, REL-01, REL-02, REL-03, REL-04, REL-05, QA-01, QA-02, DOC-01 |
| Sedang | 18 | SEC-06–09, REL-06–08, TEST-01, TEST-02, TEST-04, FE-01, FE-02, FE-06, FE-07, OPS-01, OPS-02, OPS-04, DOC-02 |
| Rendah | 16 | SEC-10, SEC-11, REL-09, QA-03–06, TEST-03, FE-03, FE-04, FE-05, FE-08, OPS-03, OPS-05, DOC-03, DOC-04 |

SEC-04 (Tinggi) dimasukkan ke Fase 0 bersama temuan Kritis karena dapat dirangkai dengan SEC-09 untuk mencuri API key pengguna.

---

## 9. Definition of Done, Risiko & Rollback

### 9.1 Definition of Done (berlaku untuk setiap tugas)
1. Kode lulus `ruff format --check`, `ruff check`, `mypy`, dan `eslint`.
2. Tes baru ditambahkan untuk perilaku yang diubah, termasuk minimal satu tes regresi untuk setiap temuan keamanan.
3. CI hijau di semua job wajib.
4. Dokumentasi yang terdampak (README/ARCHITECTURE/SECURITY/DEPLOYMENT) ikut diperbarui di PR yang sama.
5. Variabel env baru didokumentasikan di README (tabel) dan `render.yaml`.
6. Untuk perubahan keamanan: ditinjau oleh orang kedua, dan skrip `smoke_security.sh` lulus di staging.

### 9.2 Risiko implementasi

| Risiko | Kemungkinan | Dampak | Mitigasi |
|---|---|---|---|
| CSP memecah UI (inline style, font) | Tinggi | Sedang | Mode `Report-Only` dulu (F1-05) |
| Validator SSRF menolak URL sah (mis. port non-standar, IPv6 publik) | Sedang | Rendah | Allowlist port yang dapat dikonfigurasi; log alasan penolakan; pesan galat jelas |
| Process pool menaikkan memori dasar (MarkItDown per worker) | Sedang | Sedang | `convert_workers` = 2 default di Render plan kecil; ukur RSS |
| Allowlist `X-LLM-Base-URL` memutus pengguna penyedia lain | Sedang | Rendah | Allowlist dari env; dokumentasikan cara menambah penyedia |
| Upgrade/pin markitdown mengubah output | Sedang | Sedang | Tes snapshot berbasis fixture (F3-02) |
| `--proxy-headers` salah konfigurasi → IP palsu lolos | Sedang | Sedang | `forwarded-allow-ips` eksplisit + tes spoofing |
| Migrasi API key dari `localStorage` mengejutkan pengguna | Rendah | Rendah | Toast penjelasan satu kali |

### 9.3 Rollback
- Setiap fase digabung sebagai PR tunggal (*squash*) sehingga rollback cukup `git revert <sha>` + redeploy.
- Perubahan perilaku yang berisiko (CSP enforce, allowlist LLM, batas ukuran baru) diberi *feature flag* env (`CSP_ENFORCE`, `LLM_ALLOWLIST_ENFORCE`, dsb.) agar dapat dimatikan tanpa redeploy kode.
- **Fase 0 tidak boleh di-rollback** ke versi rentan. Bila hotfix bermasalah, perbaikan harus *forward-fix*.

---

## 10. Lampiran: Skrip Reproduksi

### 10.1 Reproduksi lokal temuan kritis
```bash
python -m venv .venv && . .venv/bin/activate
pip install -r backend/requirements-dev.txt
LLM_API_KEY=sk-DUMMY uvicorn backend.app:app --port 8765 &

# SEC-01: path traversal
curl -s --path-as-is "http://127.0.0.1:8765/%2e%2e/%2e%2e/%2e%2e/%2e%2e/etc/passwd" | head -1
curl -s --path-as-is "http://127.0.0.1:8765/%2e%2e/backend/app.py" | head -1

# SEC-02: SSRF (server memanggil dirinya sendiri)
curl -s -X POST http://127.0.0.1:8765/api/convert/url \
  -H 'Content-Type: application/json' \
  -d '{"url":"http://user@127.0.0.1:8765/api/health"}' | head -c 200

# REL-01: event loop terblokir
python - <<'EOF'
rows = "\n".join(f"{i}," + ",".join(["abcdef"] * 20) for i in range(300000))
open("big.csv", "w").write(rows)
EOF
curl -s -o /dev/null -F files=@big.csv http://127.0.0.1:8765/api/convert/file &
sleep 0.4; time curl -s -o /dev/null http://127.0.0.1:8765/api/health   # ≫ 1 detik

# SEC-06: CORS
curl -s -i -X OPTIONS http://127.0.0.1:8765/api/convert/file \
  -H 'Origin: https://evil.com' -H 'Access-Control-Request-Method: POST' | grep -i access-control
```

### 10.2 `scripts/smoke_security.sh` (untuk dibuat di F0-07)
```bash
#!/usr/bin/env bash
# Pemakaian: scripts/smoke_security.sh https://markitdown.my.id
set -euo pipefail
BASE="${1:?base url}"
fail=0
check() { # deskripsi, perintah yang harus bernilai benar
  if eval "$2"; then echo "PASS  $1"; else echo "FAIL  $1"; fail=1; fi
}
code() { curl -s -o /dev/null -w '%{http_code}' --path-as-is "$@"; }

check "traversal %2e%2e"   '[ "$(code "$BASE/%2e%2e/%2e%2e/etc/passwd")" = 404 ]'
check "traversal ..%2f"    '[ "$(code "$BASE/..%2f..%2fetc%2fpasswd")" = 404 ]'
check "api 404"            '[ "$(code "$BASE/api/does-not-exist")" = 404 ]'
for u in "http://user@127.0.0.1/" "http://0/" "http://169.254.169.254/" "http://[::1]/" "http://2130706433/"; do
  check "ssrf $u" '[ "$(curl -s -o /dev/null -w "%{http_code}" -X POST "$BASE/api/convert/url" -H "Content-Type: application/json" -d "{\"url\":\"$u\"}")" = 422 ]'
done
check "llm base url"       '[ "$(curl -s -o /dev/null -w "%{http_code}" -X POST "$BASE/api/convert/url" -H "Content-Type: application/json" -H "X-LLM-API-Key: sk-test12345" -H "X-LLM-Base-URL: http://169.254.169.254/" -d "{\"url\":\"https://example.com\"}")" = 422 ]'
check "csp header"         'curl -sI "$BASE/" | grep -qi "^content-security-policy:"'
check "nosniff header"     'curl -sI "$BASE/" | grep -qi "^x-content-type-options: nosniff"'
check "cors evil origin"   '! curl -s -i -X OPTIONS "$BASE/api/convert/file" -H "Origin: https://evil.com" -H "Access-Control-Request-Method: POST" | grep -qi "access-control-allow-origin: https://evil.com"'
check "docs disabled"      '[ "$(code "$BASE/docs")" = 404 ]'
exit $fail
```

### 10.3 Hasil alat analisis statis (commit `f41ab9f`)
```
$ ruff format --check backend/ tests/
3 files would be reformatted, 7 files already formatted

$ ruff check backend/ tests/ --output-format concise
backend/deps.py:91:1: W293 [*] Blank line contains whitespace
backend/routers/convert.py:1:1: I001 [*] Import block is un-sorted or un-formatted
backend/routers/convert.py:49:1: W293 [*] Blank line contains whitespace
Found 3 errors.

$ mypy backend/ --ignore-missing-imports
backend/deps.py:87: error: Incompatible types in assignment (expression has type "str", target has type "bool")  [assignment]
backend/deps.py:92: error: Argument 1 to "MarkItDown" has incompatible type "**dict[str, bool]"; expected "ArchiveLimits | None"  [arg-type]
backend/deps.py:92: error: Argument 1 to "MarkItDown" has incompatible type "**dict[str, bool]"; expected "PdfLimits | None"  [arg-type]
Found 3 errors in 1 file (checked 6 source files)

$ pytest tests/ -q
1 failed, 28 passed   # gagal: test_convert_url (akses jaringan diblokir di lingkungan audit)
```
