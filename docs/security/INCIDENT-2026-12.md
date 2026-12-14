# Insiden: path traversal dan SSRF (SEC-01, SEC-02)

> **Status: DRAFT (diperbarui 2026-12-14).** Berkas ini baru memuat fakta yang sudah terbukti atau yang dinyatakan pemilik
> layanan (ditandai "keterangan pemilik", tidak saya verifikasi sendiri). Setiap tanda `⚠ ISI` adalah fakta yang hanya
> pemilik layanan yang tahu (akses dashboard Render, penyedia LLM, Cloudflare). Jangan mengisinya dengan perkiraan, dan
> jangan menulis nilai secret di berkas ini. Panduan pengisian: [`../RUNBOOK_ROTASI_SECRET_DAN_LOG.md`](../RUNBOOK_ROTASI_SECRET_DAN_LOG.md).

## 1. Ringkasan

Audit repositori menemukan dua celah yang bisa dieksploitasi tanpa autentikasi di versi lama layanan
(`https://markitdown.my.id`):

- **SEC-01, path traversal:** rute penyaji berkas statis dapat dibujuk membaca berkas di luar direktori `frontend/`
  di dalam container (kode sumber, konfigurasi, `/etc/*`).
- **SEC-02, SSRF:** endpoint konversi URL dapat diminta mengambil alamat internal (loopback, jaringan privat, layanan
  metadata cloud) karena validasi URL lemah.

Keduanya sudah diperbaiki di kode dan terverifikasi live di produksi (bagian 3). Yang **belum diketahui** adalah apakah
keduanya sempat dieksploitasi sebelum perbaikan live. Pertanyaan itu hanya bisa dijawab oleh log versi lama dan
log Cloudflare, dan hasilnya belum diisi (bagian 4).

## 2. Garis waktu

| Waktu (UTC) | Peristiwa | Sumber |
|---|---|---|
| ⚠ ISI | Deploy pertama versi rentan (awal jendela paparan) | Render → Events/Deploys |
| ⚠ ISI | Audit dilakukan dan celah dikonfirmasi secara lokal | Riwayat PR #1 |
| ⚠ ISI | Perbaikan Fase 0 (PR #1) ter-merge ke `main` | GitHub |
| ⚠ ISI | Deploy Render pertama yang memuat perbaikan, status *Live* (akhir jendela paparan) | Render → Events/Deploys |
| 2026-12-13 04:48:37–38 | Lima permintaan `GET` ke rute statis dengan hasil 404, berselang sekitar 90 ms: pola pemindai otomatis. Path tidak tercatat (disengaja) | Log Render versi baru |
| 2026-12-13 05:03 dan 05:26 | Dua kali *shutdown* lalu *start* ulang proses. Keduanya persis 15 menit setelah permintaan terakhir (04:48:38 → 05:03:38; 05:11:01 → 05:26:01): *spin down* karena idle, bukan deploy atau gangguan | Log Render versi baru |
| 2026-12-13 17:24, 19:56, 23:13 | Tiga *shutdown* lagi dengan pola yang sama: tiap siklus hidup ±14 menit 45 detik setelah start, lalu mati karena idle. Start berikutnya pukul 19:42, 22:58, dan 23:54 | Log Render versi baru |
| ±2026-12-13 | API key Render pemilik tertempel di percakapan sesi ini. Dicabut oleh pemilik (keterangan pemilik; tanggal pencabutan: ⚠ ISI) | Percakapan sesi; Render → Account Settings → API Keys |
| 2026-12-13 ±05:34 | Smoke test dari lingkungan audit terhadap produksi: 14 `PASS`, 1 `WARN`, 0 `FAIL` | Hasil skrip dan log Render |
| ⚠ ISI | Smoke test dari komputer pemilik layanan: 14 `PASS`, 1 `WARN`, kode keluar 0 | Hasil yang ditempel pemilik |

Restart 05:03 dan 05:26 (dan lima *shutdown* sesudahnya) dijelaskan oleh *spin down* karena idle pada layanan Render paket
gratis: layanan mati setelah 15 menit tanpa permintaan dan dibangunkan oleh permintaan berikutnya. Paket layanan adalah
paket gratis menurut keterangan pemilik; pola 15 menit persis di log sejalan dengan itu. Konfirmasi di Render → Settings →
Instance Type: ⚠ ISI. Permintaan yang membangunkan layanan tidak tampak di log karena `/api/health` sengaja tidak dicatat
di access log, atau karena potongan log yang dibagikan sudah disaring. Penyebab pastinya tidak diketahui.

## 3. Bukti perbaikan live

Smoke test: `scripts/smoke_security.sh https://markitdown.my.id` (15 pemeriksaan).

| Pemeriksaan | Hasil |
|---|---|
| Tiga pemeriksaan path traversal | `PASS` |
| Rute `/api/*` yang tidak ada mengembalikan 404 | `PASS` |
| Halaman depan terlayani | `PASS` |
| Lima probe SSRF ke alamat internal (userinfo, `0`, metadata cloud, IPv6 loopback, `localhost.`) | `PASS` (422 dari aplikasi) |
| Probe SSRF dengan alamat desimal | `WARN`: diblokir WAF Cloudflare (HTTP 403, `server: cloudflare`) sebelum sampai ke aplikasi |
| Dua pemeriksaan base URL LLM (IP metadata, host di luar allowlist) | `PASS` (422) |
| Konversi URL publik tetap berfungsi (DNS pinning) | `PASS` |
| Tidak ada skrip CDN pihak ketiga | `PASS` |

Yang dibuktikan oleh log aplikasi pada run 05:34: tujuh `POST /api/convert/url` dijawab 422 (lima probe SSRF dan dua
pemeriksaan base URL LLM) dan satu konversi publik dijawab 200. Ketiga probe traversal dan probe alamat desimal **tidak
muncul di log aplikasi**, artinya dicegat atau dinormalisasi oleh Cloudflare sebelum sampai ke origin.

**Batas kesimpulan.** Smoke test memeriksa keadaan *sekarang*. Ia tidak menjawab apakah celah dipakai di masa lalu.
Penolakan oleh aplikasi untuk alamat desimal hanya teruji di CI dan lokal, bukan di produksi.

## 4. Pemeriksaan log

- Sumber yang diperiksa: ⚠ ISI (Render / Cloudflare)
- Rentang waktu: ⚠ ISI (dari – sampai)
- Masa simpan yang terlihat: **maksimal 7 hari** di Render (paket gratis; keterangan pemilik). Cloudflare: ⚠ ISI
- Log versi lama diekspor ke penyimpanan aman? ⚠ ISI (ya / tidak, bila ya: hash `sha256sum`)
- Pola yang dicari: `%2e%2e`, `..%2f`, `..%5c`, `/proc/`, `etc/passwd`, `.env`, `app.py`, dan lonjakan `POST /api/convert/url`
- Temuan: ⚠ ISI (jumlah hit, IP, rentang waktu, status) atau "tidak ada"
- Batas kesimpulan: log Render yang bisa diambil hanya 7 hari ke belakang dari saat pengambilan. **Paparan sebelum awal
  jendela itu tidak bisa diperiksa dari Render**, jadi bagian ini tidak akan pernah bisa menyatakan "tidak ada
  eksploitasi" untuk periode sebelumnya. Dengan pemeriksaan yang dikerjakan pada 2026-12-14, jendelanya paling awal
  sekitar 2026-12-07. Apakah itu mencakup periode versi rentan bergantung pada tanggal deploy pertama dan deploy
  perbaikan (bagian 2): ⚠ ISI. Cloudflare mungkin menyimpan lebih lama, tergantung paket: ⚠ ISI.

Aturan membaca hasil (dari runbook, bagian 3.4): satu hit berpola traversal pada versi lama dianggap *kemungkinan
berhasil*, karena rute lama menjawab 200 dengan `index.html` untuk path yang tidak ada dan log uvicorn tidak mencatat
ukuran respons. Tidak adanya temuan **bukan** bukti aman.

Catatan dari log versi baru: versi baru sengaja tidak mencatat path, IP, atau query. Log itu tidak bisa dipakai
untuk mencari serangan, hanya untuk memverifikasi perilaku aplikasi.

## 5. Rotasi secret

Pemeriksaan log tidak mengubah keputusan rotasi: semua isi environment container dianggap terpapar.

| Secret | Ada di Render? | Tanggal diganti | Yang lama dicabut | Catatan penggunaan penyedia |
|---|---|---|---|---|
| `LLM_API_KEY` | ⚠ ISI | ⚠ ISI | ⚠ ISI | ⚠ ISI (ada lonjakan / tidak) |
| `METRICS_TOKEN` | ⚠ ISI | ⚠ ISI | ⚠ ISI | tidak berlaku |
| Variabel lain yang tidak ada di `render.yaml` | ⚠ ISI | ⚠ ISI | ⚠ ISI | ⚠ ISI |
| Deploy hook URL | ⚠ ISI | ⚠ ISI | ⚠ ISI | tidak berlaku |
| API key Render milik pemilik (tertempel di percakapan sesi ini; nilainya tidak disimpan dalam berkas) | ya, di akun | tidak berlaku | dicabut (keterangan pemilik) tanggal ⚠ ISI | key ini bisa membaca semua environment variable di akun: periksa apakah ada permintaan API tak dikenal di Render ⚠ ISI |
| Secret di Environment Group / Secret Files | ⚠ ISI | ⚠ ISI | ⚠ ISI | ⚠ ISI |

Pemeriksaan akun: 2FA aktif di Render, GitHub, dan Cloudflare: ⚠ ISI. Audit log GitHub dan *Team members* Render tanpa
entri yang tidak dikenal: ⚠ ISI.

## 6. Dampak

- Aplikasi **tidak menyimpan** unggahan maupun hasil konversi (diproses di memori) dan tidak punya basis data pengguna,
  sehingga paparan data pengguna dari celah ini kecil. Itu klaim tentang desain aplikasi, bukan bukti bahwa tidak ada
  yang terbaca. Konfirmasi bahwa tidak ada penyimpanan tambahan yang Anda pasang sendiri: ⚠ ISI.
- Repositori tidak memuat secret (gitleaks memindai seluruh riwayat git di CI), jadi pembacaan kode sumber tidak
  membocorkan kunci.
- Dampak yang terkonfirmasi: ⚠ ISI ("tidak ada bukti eksploitasi" atau rincian).

## 7. Keputusan

- Pemberitahuan ke pihak lain (pengguna, penyedia, otoritas): ⚠ ISI beserta alasannya. Ini keputusan hukum;
  konsultasikan bila ada data milik pihak lain yang mungkin terbaca.

## 8. Tindak lanjut

Sudah selesai di kode (PR #1 sampai #16, CI hijau di `main`): penyaji statis aman, validasi URL dengan DNS pinning,
allowlist base URL LLM, pembatasan laju, batas konkurensi dan ukuran, CSP, pemindaian gitleaks/Trivy/bandit/pip-audit
di CI, dan skrip smoke test.

Menunggu pemilik layanan:

- [ ] Ambil log yang masih ada (Render maksimal 7 hari; Cloudflare sesuai paket), lalu isi bagian 4
- [ ] Rotasi secret, lalu isi bagian 5
- [ ] Set `CONVERT_WORKERS=1` di Render (log produksi menunjukkan 2 worker) dan cek `TRUSTED_PROXY_HOPS=1`
- [x] Restart 05:03 dan 05:26: dijelaskan (*spin down* idle, bagian 2)
- [x] API key Render yang tertempel di percakapan: dicabut (keterangan pemilik)
- [ ] GitHub: *private vulnerability reporting*, *secret scanning*, *Dependabot alerts*, branch protection `main`
- [ ] Set `CSP_ENFORCE=true` setelah beberapa hari tanpa laporan pelanggaran CSP
- [ ] Hapus branch `claude/...` yang sudah ter-merge
