# Runbook: rotasi secret dan pemeriksaan log produksi

Dokumen ini untuk satu tugas: memastikan bahwa celah path traversal dan SSRF yang ditemukan audit
([`AUDIT_DAN_RENCANA_PERBAIKAN.md`](AUDIT_DAN_RENCANA_PERBAIKAN.md), SEC-01 dan SEC-02) tidak meninggalkan
kerusakan di produksi, lalu menutup kemungkinan itu. Tugasnya dikerjakan oleh pemilik layanan: semua langkah
memerlukan akses ke dashboard Render, penyedia LLM, dan (bila dipakai) Cloudflare.

> **Yang tidak bisa dibuktikan oleh dokumen ini.** Log dapat menunjukkan bahwa celah *dicoba*. Log hampir
> tidak pernah bisa membuktikan bahwa celah *tidak* dipakai (lihat bagian 3.4). Karena itu rotasi secret
> (bagian 2) dikerjakan **apa pun hasil pemeriksaan log**.

## 0. Ringkasan urutan

| # | Langkah | Mengapa urutannya begini |
|---|---|---|
| 1 | Pastikan versi yang diperbaiki sedang berjalan | Rotasi sebelum perbaikan live berisiko: secret baru bisa dibaca lagi. |
| 2 | Rotasi secret | Menutup kerusakan yang mungkin sudah terjadi. |
| 3 | Periksa log | Menilai seberapa besar paparannya dan mencari bukti. |
| 4 | Catat insidennya | Bukti dan keputusan tidak boleh hanya ada di ingatan. |

## 1. Pastikan versi yang diperbaiki sedang berjalan

1. Di dashboard Render, buka layanan web, tab **Events/Deploys**. Deploy terbaru harus dari commit di `main` dan berstatus
   *Live*. Bandingkan hash commit-nya dengan `main` di GitHub.
2. Jalankan smoke test dari komputer Anda (butuh `bash` dan `curl`):
   ```bash
   git clone https://github.com/lightnet19/markdownconverter.git && cd markdownconverter
   bash scripts/smoke_security.sh https://markitdown.my.id
   echo "exit=$?"
   ```
3. Hasil yang bisa diterima: tidak ada `FAIL`, dan kode keluar 0. Baris `WARN` untuk `http://2130706433/` wajar bila domain
   Anda di belakang Cloudflare: permintaan diblokir WAF sebelum sampai ke aplikasi.
4. `FAIL ... (no response from server)` berarti koneksinya gagal (URL salah, DNS, atau jaringan Anda). Itu bukan hasil
   keamanan; perbaiki koneksinya lalu jalankan ulang. `FAIL ... (got 429)` berarti batas laju: tunggu 60 detik.
5. **Jangan lanjut ke langkah 2 bila ada `FAIL` pada baris traversal atau SSRF.** Versi lama masih melayani trafik.

## 2. Rotasi secret

### 2.1 Apa yang mungkin terbaca

Celah SEC-01 memungkinkan pembacaan berkas apa pun yang bisa dibaca proses aplikasi di dalam container: kode sumber,
berkas konfigurasi, dan `/etc/*`. Audit mencatat bahwa `/proc/self/environ` kebetulan mengembalikan isi kosong lewat
rute itu, jadi variabel lingkungan kemungkinan *tidak* terbaca secara langsung. **Itu pengamatan lokal, bukan jaminan**
untuk produksi. Perlakukan semua yang ada di container sebagai terpapar.

Repositori ini tidak memuat secret (gitleaks memindai seluruh riwayat git di CI), jadi kode sumber yang terbaca tidak
membocorkan kunci. Yang perlu dirotasi adalah isi **environment** layanan.

### 2.2 Daftar secret yang harus diperiksa

Buka layanan di Render → **Environment**. Periksa juga **Environment Groups** yang tertaut dan **Secret Files**.

| Secret | Dari mana | Cara rotasi |
|---|---|---|
| `LLM_API_KEY` (bila terisi) | `render.yaml` (`sync: false`) | Cabut di dashboard penyedia, buat kunci baru, isi di Render |
| `METRICS_TOKEN` (bila terisi) | `render.yaml` (`sync: false`) | Buat token acak baru: `openssl rand -hex 32` |
| `LLM_BASE_URL` | opsional | Bukan secret, tetapi periksa tidak diubah |
| Variabel lain yang **tidak ada di `render.yaml`** | Ditambahkan manual di dashboard | Anggap secret; rotasi di sumbernya |
| Deploy hook URL (bila pernah dibuat) | Render → Settings | Regenerasi hook |
| Token yang tertanam di Environment Group | Render | Rotasi di sumbernya |

Pertanyaan yang perlu dijawab dengan jujur: *apakah ada variabel di dashboard yang tidak saya kenali atau tidak lagi dipakai?*
Hapus yang tidak dipakai, rotasi yang dipakai.

Kunci LLM milik **pengunjung** (header `X-LLM-API-Key`) tidak disimpan dan tidak dicatat oleh aplikasi, jadi tidak ada yang
perlu dirotasi untuk mereka.

### 2.3 Prosedur untuk setiap secret

1. **Buat dulu yang baru**, jangan cabut yang lama dulu: untuk `LLM_API_KEY`, buat kunci kedua di dashboard penyedia.
2. Di Render → **Environment**, ganti nilainya dan simpan. Render akan men-deploy ulang layanan (nama tombol dan
   perilakunya bisa berbeda; pastikan deploy ulang benar-benar terjadi di tab *Events*).
3. Tunggu status *Live*, uji fungsi yang memakai secret itu (mis. unggah gambar dengan OCR bila `LLM_API_KEY` dipakai).
4. **Baru cabut yang lama** di dashboard penyedia.
5. Untuk `LLM_API_KEY`: buka halaman penggunaan penyedia dan periksa lonjakan atau permintaan pada jam yang tidak wajar sejak
   deploy pertama layanan ini. Itu satu-satunya cara melihat apakah kunci itu pernah dipakai pihak lain.
6. Simpan nilai baru hanya di manajer password. Jangan tempel di chat, issue, atau commit.

### 2.4 Akun di sekitar layanan

Bukan bagian dari celah, tetapi murah dan layak dilakukan sekali:

- Aktifkan 2FA di Render, GitHub, dan Cloudflare (bila dipakai).
- Di GitHub → Settings → Security log (akun) dan **Audit log** repo: cari login atau penambahan kunci/token yang tidak Anda kenali.
- Di Render, tinjau **Team members** dan riwayat deploy: tidak ada deploy yang tidak Anda lakukan.

## 3. Periksa log

### 3.1 Di mana buktinya, dan mengapa log aplikasi saja tidak cukup

| Sumber | Isi | Keterbatasan |
|---|---|---|
| **Log Render** versi lama | Uvicorn mencetak satu baris per permintaan (metode, path, status, alamat klien) | Hanya ada untuk periode **sebelum** versi terbaru ter-deploy. Berapa lama log disimpan tergantung paket Render Anda: **ekspor secepatnya**. |
| **Log Render** versi baru | Hanya log JSON aplikasi | Versi baru **sengaja tidak mencatat** path, IP, atau query (`--no-access-log`, demi privasi). Tidak berguna untuk mencari serangan. |
| **Cloudflare** (bila domain di belakangnya, seperti `markitdown.my.id`) | Analitik lalu lintas dan *Security Events* (WAF), lengkap dengan URI dan IP | Fitur dan masa simpan bergantung pada paket Cloudflare Anda. Ini sering sumber terbaik. |

Catatan penting soal Cloudflare: secara bawaan Cloudflare dapat **menormalkan URL** (mis. urutan naik-direktori) sebelum
meneruskannya ke origin. Bila pengaturan itu aktif, sebagian payload mungkin tidak pernah sampai ke Render. Itu *bisa* berarti
celahnya tidak pernah terkena, tetapi **jangan dianggap sebagai perlindungan**: Anda tidak tahu seberapa lama pengaturan itu
aktif dan bentuk encoding mana yang lolos.

### 3.2 Cara mengambil log

**Render.** Di layanan → **Logs**: atur rentang waktu selama mungkin, lalu gunakan kolom pencarian. Bila kolom pencarian tidak
mendukung ekspresi reguler, cari satu pola per pencarian (daftar di 3.3). Bila ada opsi mengunduh atau streaming log, simpan
ke berkas di komputer Anda, mis. `render-logs.txt`. (Antarmuka Render berubah dari waktu ke waktu; ikuti yang tampil di dashboard Anda.)

**Cloudflare.** Di domain → **Security → Events** dan **Analytics → Traffic**. Filter dengan *URI Path* atau *Request URI*
yang memuat pola di bawah, untuk rentang waktu sepanjang yang tersedia. Bila paket Anda punya *Logs* atau *Logpush*, aktifkan
untuk ke depannya.

### 3.3 Pola yang dicari

Cari tanpa membedakan huruf besar-kecil. Pola path traversal:

```
%2e%2e   ..%2f   %2e%2e%2f   ..%5c   %2e%2e%5c   /proc/   etc/passwd   etc%2fpasswd
```

Path yang meminta berkas aplikasi atau konfigurasi: `app.py`, `backend/`, `.env`, `requirements`, `Dockerfile`, `render.yaml`.

Untuk SSRF, log versi lama hanya mencatat path `POST /api/convert/url` (tanpa isi permintaan), jadi **isi URL yang diminta
tidak terlihat**. Yang bisa dilihat: lonjakan permintaan ke endpoint itu dari satu IP, atau banyak status 422 (penolakan).

Pada berkas log yang sudah diunduh:

```bash
# Path traversal dan berkas sensitif
grep -aiE '%2e%2e|\.\.%2f|\.\.%5c|/proc/|etc/passwd|etc%2fpasswd|app\.py|\.env' render-logs.txt > hits-traversal.txt
wc -l hits-traversal.txt

# Alamat klien yang paling sering muncul pada hasil itu (format uvicorn: "IP:PORT - ...")
grep -aoE '[0-9]{1,3}(\.[0-9]{1,3}){3}:[0-9]+ - "[A-Z]+ [^"]*"' hits-traversal.txt | head -50

# Pemindai yang menembak endpoint konversi URL
grep -aoE '[0-9]{1,3}(\.[0-9]{1,3}){3}:[0-9]+ - "POST /api/convert/url' render-logs.txt | cut -d: -f1 | sort | uniq -c | sort -rn | head
```

Perintah di atas saya uji pada baris contoh berformat uvicorn (`INFO:     IP:PORT - "GET /path HTTP/1.1" 200 OK`), bukan pada log
Render sungguhan. Bila log Anda berformat lain (mis. awalan waktu yang berbeda), sesuaikan polanya.

### 3.4 Cara membaca hasilnya, termasuk batasnya

- **Tidak ada temuan.** Bukan bukti aman: log mungkin sudah terhapus (masa simpan), atau permintaan dicatat di tempat lain.
  Catat rentang waktu log yang sempat diperiksa, dan teruskan ke langkah 2 (rotasi).
- **Ada permintaan berpola traversal, status 404 atau 400.** Percobaan yang gagal. Catat IP dan waktunya.
- **Ada permintaan berpola traversal, status 200.** **Jangan menyimpulkan keberhasilan atau kegagalan dari status saja.** Rute lama
  menjawab `200` dengan `index.html` untuk path yang tidak ada, jadi `200` bisa berarti file dibaca *atau* hanya halaman depan.
  Log uvicorn tidak mencatat ukuran respons. Perlakukan setiap hit sebagai kemungkinan berhasil.
- **Banyak hit dari satu IP dalam waktu singkat.** Pola pemindai otomatis; semakin banyak variasi path, semakin kemungkinan
  mereka mencari berkas tertentu.
- **Hit dari alamat IP Anda sendiri** (mis. saat Anda atau saya menjalankan smoke test) adalah wajar. Cocokkan waktunya.

Karena status dan ukuran tidak cukup, keputusan praktisnya: **bila ada satu saja hit berpola traversal pada versi lama, anggap
berkas yang diminta terbaca**, dan pastikan tidak ada secret di berkas itu (rotasi di bagian 2 sudah mencakup ini).

### 3.5 Bila log menunjukkan sesuatu yang mengkhawatirkan

1. Jangan hapus log. Simpan salinan beserta hash-nya (`sha256sum render-logs.txt`).
2. Pastikan rotasi bagian 2 selesai, termasuk variabel yang tidak ada di `render.yaml`.
3. Periksa penyedia LLM (penggunaan tak wajar) dan akun yang terhubung (bagian 2.4).
4. Aplikasi ini **tidak menyimpan** unggahan atau hasil konversi (diproses di memori), dan tidak punya basis data pengguna.
   Karena itu paparan data pengguna dari celah ini kecil; jangan menyatakannya nol tanpa memeriksa apakah Anda menambahkan
   penyimpanan lain.
5. Bila ada data milik pihak lain yang mungkin terbaca, pertimbangkan kewajiban pemberitahuan menurut hukum yang berlaku bagi
   Anda. Itu keputusan hukum, bukan teknis; konsultasikan.

## 4. Catat insidennya

Buat berkas `docs/security/INCIDENT-2026-12.md` (sesuai rencana F0-07 di dokumen audit) dengan isi **fakta yang Anda ketahui**.
Jangan menyalin secret ke dalamnya. Kerangka:

```markdown
# Insiden: path traversal dan SSRF (SEC-01, SEC-02)

- Perkiraan awal paparan: <tanggal deploy pertama versi rentan>
- Versi perbaikan live sejak: <tanggal/jam, hash commit>
- Smoke test produksi: <tanggal, hasil: n PASS / n WARN / n FAIL>

## Pemeriksaan log
- Sumber yang diperiksa: <Render / Cloudflare>, rentang <dari - sampai>
- Masa simpan yang terlihat: <...>
- Temuan: <jumlah hit, IP, rentang waktu, status> / <tidak ada>
- Batas kesimpulan: <mis. log sebelum <tanggal> sudah terhapus>

## Rotasi
| Secret | Tanggal diganti | Yang lama dicabut | Catatan penggunaan penyedia |
|---|---|---|---|

## Keputusan
- <apakah ada pemberitahuan ke pihak lain, alasan>

## Tindak lanjut
- <branch protection, secret scanning, CSP enforce, dsb.>
```

## 5. Setelah selesai

- Atur `TRUSTED_PROXY_HOPS=1` dan `CONVERT_WORKERS=1` bila belum sama dengan `render.yaml` (Blueprint tidak otomatis
  menyinkronkan layanan yang sudah ada).
- Di GitHub: aktifkan *private vulnerability reporting*, *secret scanning*, *Dependabot alerts*, dan branch protection
  untuk `main` (setiap push ke `main` ter-deploy otomatis ke produksi).
- Jadwalkan ulang smoke test setelah setiap deploy besar, dan simpan log lebih lama bila paket Anda memungkinkan.
