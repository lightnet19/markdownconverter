/* ===================================================================
   Markdown Converter — Internationalization (i18n)
   English (default) · Indonesian (id) · Japanese (ja) · Arabic (ar) · Chinese (zh)
   =================================================================== */

window.I18N = {
  langs: ['en', 'id', 'ja', 'ar', 'zh'],
  labels: { en: 'English', id: 'Bahasa Indonesia', ja: '日本語', ar: 'العربية', zh: '中文' },
  flags: { en: '🇬🇧', id: '🇮🇩', ja: '🇯🇵', ar: '🇸🇦', zh: '🇨🇳' },

  strings: {
    // ---- Advanced Options ----
    'advanced.title': {
      en: 'Advanced Options (OCR & LLM)',
      id: 'Opsi Lanjutan (OCR & LLM)',
      ja: '詳細設定 (OCR & LLM)',
      ar: 'خيارات متقدمة (OCR و LLM)',
      zh: '高级选项 (OCR & LLM)'
    },
    'advanced.description': {
      en: 'Provide an LLM API Key to enable <strong>OCR for Images</strong>. This is NOT required for standard documents (PDF, DOCX). Supports OpenAI-compatible APIs from allowed providers. The key is sent to our server only to forward your request to the LLM provider; it is not stored on the server. By default it is kept for this browser session only.',
      id: 'Masukkan LLM API Key untuk mengaktifkan <strong>OCR pada Gambar</strong>. Ini TIDAK diperlukan untuk dokumen standar (PDF, DOCX). Mendukung API kompatibel OpenAI dari penyedia yang diizinkan. Kunci dikirim ke server kami hanya untuk meneruskan permintaan ke penyedia LLM dan tidak disimpan di server. Secara bawaan kunci hanya disimpan selama sesi browser ini.',
      ja: '<strong>画像OCR</strong>を有効にするには、LLM APIキーを入力してください。標準ドキュメント（PDF、DOCX）には不要です。許可されたプロバイダーのOpenAI互換APIをサポートします。キーはLLMプロバイダーへ転送するためにのみサーバーへ送信され、サーバーには保存されません。既定ではこのブラウザセッション中のみ保持されます。',
      ar: 'قدم مفتاح API LLM لتمكين <strong>التعرف الضوئي على الحروف (OCR) للصور</strong>. هذا غير مطلوب للمستندات القياسية (PDF، DOCX). يدعم واجهات متوافقة مع OpenAI من مزودين مسموح بهم. يُرسل المفتاح إلى خادمنا فقط لتمرير طلبك إلى مزود LLM ولا يُخزَّن على الخادم. افتراضيًا يُحفظ طوال جلسة المتصفح هذه فقط.',
      zh: '提供 LLM API 密钥以启用<strong>图片 OCR</strong>。标准文档（PDF、DOCX）不需要此密钥。支持允许的提供商的 OpenAI 兼容 API。密钥仅用于将您的请求转发给 LLM 提供商，不会保存在服务器上。默认仅在当前浏览器会话中保留。',
    },
    'advanced.remember': {
      en: 'Remember on this device',
      id: 'Ingat di perangkat ini',
      ja: 'このデバイスに保存する',
      ar: 'تذكّر على هذا الجهاز',
      zh: '在此设备上记住',
    },
    'advanced.clearKey': {
      en: 'Clear saved key',
      id: 'Hapus kunci tersimpan',
      ja: '保存したキーを削除',
      ar: 'مسح المفتاح المحفوظ',
      zh: '清除已保存的密钥',
    },
    'toast.requestTooLarge': {
      en: 'Total size too large (max {max} MB per upload). Remove some files.',
      id: 'Ukuran total terlalu besar (maks {max} MB per unggahan). Kurangi jumlah file.',
      ja: '合計サイズが大きすぎます（1回あたり最大 {max} MB）。ファイルを減らしてください。',
      ar: 'الحجم الإجمالي كبير جدًا (الحد الأقصى {max} ميغابايت لكل رفع). أزل بعض الملفات.',
      zh: '总大小过大（每次上传最多 {max} MB）。请减少文件。',
    },
    'theme.toggle': {
      en: 'Toggle dark/light theme',
      id: 'Ganti tema gelap/terang',
      ja: 'ダーク/ライトテーマを切り替え',
      ar: 'تبديل السمة الداكنة/الفاتحة',
      zh: '切换深色/浅色主题',
    },
    'theme.dark': {
      en: 'dark',
      id: 'gelap',
      ja: 'ダーク',
      ar: 'الداكنة',
      zh: '深色',
    },
    'theme.light': {
      en: 'light',
      id: 'terang',
      ja: 'ライト',
      ar: 'الفاتحة',
      zh: '浅色',
    },
    'tab.label': {
      en: 'Input method',
      id: 'Metode input',
      ja: '入力方法',
      ar: 'طريقة الإدخال',
      zh: '输入方式',
    },
    'results.label': {
      en: 'Results',
      id: 'Hasil',
      ja: '結果',
      ar: 'النتائج',
      zh: '结果',
    },
    'editor.stats': {
      en: 'Chars: {chars} · Words: {words} · Lines: {lines}',
      id: 'Karakter: {chars} · Kata: {words} · Baris: {lines}',
      ja: '文字数: {chars} · 単語数: {words} · 行数: {lines}',
      ar: 'الأحرف: {chars} · الكلمات: {words} · الأسطر: {lines}',
      zh: '字符: {chars} · 词: {words} · 行: {lines}',
    },
    'file.remove': {
      en: 'Remove file',
      id: 'Hapus file',
      ja: 'ファイルを削除',
      ar: 'إزالة الملف',
      zh: '移除文件',
    },
    'preview.error': {
      en: 'Preview error',
      id: 'Kesalahan pratinjau',
      ja: 'プレビューエラー',
      ar: 'خطأ في المعاينة',
      zh: '预览出错',
    },
    'preview.blockedImage': {
      en: 'External image blocked',
      id: 'Gambar eksternal diblokir',
      ja: '外部画像はブロックされました',
      ar: 'تم حظر صورة خارجية',
      zh: '已阻止外部图片',
    },
    'ocr.badge': {
      en: 'OCR enabled on this server',
      id: 'OCR aktif di server ini',
      ja: 'このサーバーでOCRが有効',
      ar: 'OCR مفعّل على هذا الخادم',
      zh: '此服务器已启用 OCR',
    },
    'history.quotaFull': {
      en: 'Browser storage is full; the oldest history entries were removed.',
      id: 'Penyimpanan browser penuh; entri riwayat terlama dihapus.',
      ja: 'ブラウザの保存容量が不足しているため、古い履歴を削除しました。',
      ar: 'مساحة تخزين المتصفح ممتلئة؛ تمت إزالة أقدم عناصر السجل.',
      zh: '浏览器存储已满，已删除最早的历史记录。',
    },
    'history.tooLarge': {
      en: 'This result was too large to keep in history.',
      id: 'Hasil ini terlalu besar untuk disimpan di riwayat.',
      ja: 'この結果は大きすぎるため履歴に保存されていません。',
      ar: 'هذه النتيجة كبيرة جدًا للاحتفاظ بها في السجل.',
      zh: '此结果过大，未保存到历史记录。',
    },
    'error.RATE_LIMITED': {
      en: 'Too many requests. Please wait a minute and try again.',
      id: 'Terlalu banyak permintaan. Tunggu semenit lalu coba lagi.',
      ja: 'リクエストが多すぎます。1分ほど待ってからもう一度お試しください。',
      ar: 'طلبات كثيرة جدًا. يرجى الانتظار دقيقة ثم المحاولة مرة أخرى.',
      zh: '请求过多，请等待一分钟后重试。',
    },
    'error.PAYLOAD_TOO_LARGE': {
      en: 'The upload is too large.',
      id: 'Unggahan terlalu besar.',
      ja: 'アップロードが大きすぎます。',
      ar: 'حجم الرفع كبير جدًا.',
      zh: '上传内容过大。',
    },
    'error.NOT_IMPLEMENTED': {
      en: 'This feature (OCR with your own API key) is not available on this server.',
      id: 'Fitur ini (OCR dengan API key Anda sendiri) tidak tersedia di server ini.',
      ja: 'この機能（独自APIキーによるOCR）はこのサーバーでは利用できません。',
      ar: 'هذه الميزة (OCR بمفتاح API الخاص بك) غير متاحة على هذا الخادم.',
      zh: '此服务器不支持该功能（使用自有 API 密钥的 OCR）。',
    },
    'error.INTERNAL_ERROR': {
      en: 'Something went wrong on the server. Please try again.',
      id: 'Terjadi kesalahan di server. Silakan coba lagi.',
      ja: 'サーバーでエラーが発生しました。もう一度お試しください。',
      ar: 'حدث خطأ في الخادم. يرجى المحاولة مرة أخرى.',
      zh: '服务器出错，请重试。',
    },
    'ferr.FILE_TOO_LARGE': {
      en: 'File too large (max {max_mb} MB).',
      id: 'File terlalu besar (maks. {max_mb} MB).',
      ja: 'ファイルが大きすぎます（最大 {max_mb} MB）。',
      ar: 'الملف كبير جدًا (الحد الأقصى {max_mb} ميغابايت).',
      zh: '文件过大（最大 {max_mb} MB）。',
    },
    'ferr.TIMEOUT': {
      en: 'Conversion timed out after {seconds} seconds.',
      id: 'Konversi melewati batas waktu {seconds} detik.',
      ja: '変換が {seconds} 秒でタイムアウトしました。',
      ar: 'انتهت مهلة التحويل بعد {seconds} ثانية.',
      zh: '转换在 {seconds} 秒后超时。',
    },
    'ferr.WORKER_CRASHED': {
      en: 'The file could not be processed safely.',
      id: 'Berkas tidak dapat diproses dengan aman.',
      ja: 'このファイルを安全に処理できませんでした。',
      ar: 'تعذرت معالجة الملف بأمان.',
      zh: '无法安全地处理该文件。',
    },
    'ferr.UNSUPPORTED_FORMAT': {
      en: 'Unsupported format: {ext}',
      id: 'Format tidak didukung: {ext}',
      ja: '未対応の形式です: {ext}',
      ar: 'تنسيق غير مدعوم: {ext}',
      zh: '不支持的格式：{ext}',
    },
    'ferr.AUDIO_DISABLED': {
      en: 'Audio transcription is disabled on this server because it would send the audio to a third-party service.',
      id: 'Transkripsi audio dinonaktifkan di server ini karena audio akan dikirim ke layanan pihak ketiga.',
      ja: 'このサーバーでは、音声がサードパーティのサービスに送信されるため、音声の文字起こしは無効です。',
      ar: 'تم تعطيل تفريغ الصوت على هذا الخادم لأنه سيرسل الصوت إلى خدمة طرف ثالث.',
      zh: '此服务器已禁用音频转写，因为音频会被发送到第三方服务。',
    },
    'ferr.RESOURCE_LIMIT': {
      en: 'The file is too large or complex to convert safely.',
      id: 'Berkas terlalu besar atau kompleks untuk dikonversi dengan aman.',
      ja: 'ファイルが大きすぎるか複雑すぎるため、安全に変換できません。',
      ar: 'الملف كبير أو معقد جدًا بحيث لا يمكن تحويله بأمان.',
      zh: '文件过大或过于复杂，无法安全转换。',
    },
    'ferr.PDF_PASSWORD': {
      en: 'This PDF is password-protected. Remove the password (open it in a PDF viewer and save an unprotected copy) and try again.',
      id: 'PDF ini dilindungi kata sandi. Hapus kata sandinya (buka di pembaca PDF lalu simpan salinan tanpa proteksi) dan coba lagi.',
      ja: 'このPDFはパスワードで保護されています。パスワードを解除し（PDFビューアで開き、保護なしのコピーを保存）、もう一度お試しください。',
      ar: 'ملف PDF هذا محمي بكلمة مرور. أزل كلمة المرور (افتحه في عارض PDF واحفظ نسخة غير محمية) ثم حاول مرة أخرى.',
      zh: '此 PDF 受密码保护。请移除密码（在 PDF 阅读器中打开并另存为无保护的副本）后重试。',
    },
    'ferr.PDF_FAILED': {
      en: 'PDF conversion failed. The file may be corrupted or image-only (a scan without a text layer).',
      id: 'Konversi PDF gagal. Berkas mungkin rusak atau hanya berisi gambar (hasil pindai tanpa lapisan teks).',
      ja: 'PDFの変換に失敗しました。ファイルが破損しているか、画像のみ（テキストレイヤーのないスキャン）の可能性があります。',
      ar: 'فشل تحويل PDF. قد يكون الملف تالفًا أو صورًا فقط (مسح ضوئي بلا طبقة نصية).',
      zh: 'PDF 转换失败。文件可能已损坏，或仅包含图像（没有文本层的扫描件）。',
    },
    'ferr.CONVERSION_FAILED': {
      en: 'Conversion failed. The file may be corrupted or malformed.',
      id: 'Konversi gagal. Berkas mungkin rusak atau formatnya tidak valid.',
      ja: '変換に失敗しました。ファイルが破損しているか、形式が不正な可能性があります。',
      ar: 'فشل التحويل. قد يكون الملف تالفًا أو غير صالح.',
      zh: '转换失败。文件可能已损坏或格式不正确。',
    },
    'ferr.URL_UNRESOLVED': {
      en: 'The host of this URL could not be found.',
      id: 'Host pada URL ini tidak ditemukan.',
      ja: 'このURLのホストが見つかりませんでした。',
      ar: 'تعذر العثور على مضيف هذا الرابط.',
      zh: '找不到此 URL 的主机。',
    },
    'ferr.URL_NON_PUBLIC': {
      en: 'This URL points to a non-public address, which is not allowed.',
      id: 'URL ini mengarah ke alamat non-publik, yang tidak diizinkan.',
      ja: 'このURLは非公開アドレスを指しているため、利用できません。',
      ar: 'يشير هذا الرابط إلى عنوان غير عام، وهذا غير مسموح.',
      zh: '此 URL 指向非公共地址，不被允许。',
    },
    'ferr.URL_INVALID': {
      en: 'This is not a valid URL.',
      id: 'Ini bukan URL yang valid.',
      ja: '有効なURLではありません。',
      ar: 'هذا ليس رابطًا صالحًا.',
      zh: '这不是有效的 URL。',
    },
    'ferr.URL_SCHEME': {
      en: 'Only http and https URLs are allowed.',
      id: 'Hanya URL http dan https yang diizinkan.',
      ja: 'httpとhttpsのURLのみ使用できます。',
      ar: 'يُسمح فقط بروابط http و https.',
      zh: '仅允许 http 和 https URL。',
    },
    'ferr.URL_CREDENTIALS': {
      en: 'URLs that contain a username or password are not allowed.',
      id: 'URL yang memuat nama pengguna atau kata sandi tidak diizinkan.',
      ja: 'ユーザー名やパスワードを含むURLは使用できません。',
      ar: 'الروابط التي تحتوي على اسم مستخدم أو كلمة مرور غير مسموحة.',
      zh: '不允许包含用户名或密码的 URL。',
    },
    'ferr.URL_PORT': {
      en: 'This URL uses a port that is not allowed.',
      id: 'URL ini memakai port yang tidak diizinkan.',
      ja: 'このURLは許可されていないポートを使用しています。',
      ar: 'يستخدم هذا الرابط منفذًا غير مسموح.',
      zh: '此 URL 使用了不被允许的端口。',
    },
    'ferr.URL_BLOCKED': {
      en: 'This URL is not allowed.',
      id: 'URL ini tidak diizinkan.',
      ja: 'このURLは許可されていません。',
      ar: 'هذا الرابط غير مسموح.',
      zh: '不允许使用此 URL。',
    },
    'ferr.URL_TOO_LARGE': {
      en: 'The remote document is larger than the {max_mb} MB limit.',
      id: 'Dokumen jarak jauh melebihi batas {max_mb} MB.',
      ja: 'リモート文書が上限の {max_mb} MB を超えています。',
      ar: 'المستند البعيد أكبر من الحد الأقصى {max_mb} ميغابايت.',
      zh: '远程文档超过 {max_mb} MB 的限制。',
    },
    'ferr.URL_FAILED': {
      en: 'Could not fetch or convert this URL.',
      id: 'Tidak dapat mengambil atau mengonversi URL ini.',
      ja: 'このURLを取得または変換できませんでした。',
      ar: 'تعذر جلب هذا الرابط أو تحويله.',
      zh: '无法获取或转换此 URL。',
    },
    'toast.keyCleared': {
      en: 'API key cleared',
      id: 'API key dihapus',
      ja: 'APIキーを削除しました',
      ar: 'تم مسح المفتاح',
      zh: '密钥已清除',
    },
    'advanced.apiKey': {
      en: 'LLM API Key',
      id: 'LLM API Key',
      ja: 'LLM API キー',
      ar: 'مفتاح API لـ LLM',
      zh: 'LLM API 密钥'
    },
    'advanced.baseUrl': {
      en: 'Base URL (Optional)',
      id: 'Base URL (Opsional)',
      ja: 'ベースURL (任意)',
      ar: 'عنوان URL الأساسي (اختياري)',
      zh: '基础 URL (可选)'
    },
    'advanced.modelName': {
      en: 'Model Name',
      id: 'Nama Model',
      ja: 'モデル名',
      ar: 'اسم النموذج',
      zh: '模型名称'
    },

    // ---- Header ----
    'header.title': {
      en: '🚀 Markdown <span class="logo-desc">Converter</span>',
      id: '🚀 Markdown <span class="logo-desc">Converter</span>',
      ja: '🚀 Markdown <span class="logo-desc">Converter</span>',
      ar: '🚀 <span class="logo-desc">محول </span>Markdown',
      zh: '🚀 Markdown <span class="logo-desc">转换器</span>',
    },
    'header.subtitle': {
      en: 'Convert any document to clean Markdown',
      id: 'Konversi dokumen apa pun ke Markdown',
      ja: 'あらゆるドキュメントをMarkdownに変換',
      ar: 'حوّل أي مستند إلى Markdown نظيف',
      zh: '将任何文档转换为干净的 Markdown',
    },
    'hero.title': {
      en: 'Transform Documents to Markdown. <span class="gradient-text">Instantly.</span>',
      id: 'Ubah Dokumen ke Markdown. <span class="gradient-text">Seketika.</span>',
      ja: 'ドキュメントをMarkdownに。 <span class="gradient-text">一瞬で。</span>',
      ar: 'حول مستنداتك إلى ماركداون. <span class="gradient-text">في ثوانٍ.</span>',
      zh: '瞬间将文档转换为 Markdown。 <span class="gradient-text">即刻体验。</span>',
    },
    'hero.subtitle': {
      en: 'A free, fast, and privacy-first online converter. Upload PDF, DOCX, PPTX, XLSX, EPUB, or images and download clean Markdown files in seconds.',
      id: 'Konverter online gratis, cepat, dan mengutamakan privasi. Unggah PDF, DOCX, PPTX, XLSX, EPUB, atau gambar dan unduh file Markdown bersih dalam hitungan detik.',
      ja: '無料・高速・プライバシー優先のオンラインコンバーター。PDF、DOCX、PPTX、XLSX、EPUB、または画像をアップロードして、数秒でクリーンなMarkdownファイルをダウンロード。',
      ar: 'محول مجاني، سريع، ويحمي خصوصيتك. ارفع ملفات PDF أو DOCX أو PPTX أو XLSX أو EPUB أو الصور وحمل ملفات Markdown نظيفة في ثوانٍ.',
      zh: '一款免费、快速且隐私优先的在线转换器。上传 PDF、DOCX、PPTX、XLSX、EPUB 或图片，并在几秒钟内下载干净的 Markdown 文件。',
    },

    // ---- Input Tabs ----
    'tab.file': {
      en: '📁 File',
      id: '📁 File',
      ja: '📁 ファイル',
      ar: '📁 ملف',
      zh: '📁 文件',
    },
    'tab.url': {
      en: '🔗 URL',
      id: '🔗 URL',
      ja: '🔗 URL',
      ar: '🔗 رابط',
      zh: '🔗 链接',
    },

    // ---- Drop Zone ----
    'dropzone.text': {
      en: 'Drop files here or <strong>click to browse</strong>',
      id: 'Seret file di sini atau <strong>klik untuk menelusuri</strong>',
      ja: 'ファイルをドロップ または <strong>クリックして参照</strong>',
      ar: 'أسقط الملفات هنا أو <strong>انقر للتصفح</strong>',
      zh: '将文件拖到此处或<strong>点击浏览</strong>',
    },
    'dropzone.hint': {
      en: 'Supported: PDF, DOCX, PPTX, XLSX, HTML, CSV, EPUB, images, ZIP &amp; more<br>Max: 50MB per file · 10 files per batch',
      id: 'Didukung: PDF, DOCX, PPTX, XLSX, HTML, CSV, EPUB, gambar, ZIP &amp; lainnya<br>Maks: 50MB per file · 10 file per batch',
      ja: '対応形式: PDF、DOCX、PPTX、XLSX、HTML、CSV、EPUB、画像、音声、ZIP 他<br>上限: 1ファイル50MB · 10ファイル/バッチ',
      ar: 'المدعومة: PDF، DOCX، PPTX، XLSX، HTML، CSV، EPUB، صور، صوت، ZIP والمزيد<br>الحد: 50MB لكل ملف · 10 ملفات لكل دفعة',
      zh: '支持格式: PDF、DOCX、PPTX、XLSX、HTML、CSV、EPUB、图片、音频、ZIP 等<br>限制: 每个文件 50MB · 每批 10 个文件',
    },

    // ---- File List ----
    'file.status.pending': {
      en: 'Pending',
      id: 'Menunggu',
      ja: '待機中',
      ar: 'قيد الانتظار',
      zh: '等待中',
    },
    'file.status.converting': {
      en: '⏳',
      id: '⏳',
      ja: '⏳',
      ar: '⏳',
      zh: '⏳',
    },
    'file.status.done': {
      en: '✅ Done',
      id: '✅ Selesai',
      ja: '✅ 完了',
      ar: '✅ تم',
      zh: '✅ 完成',
    },
    'file.status.error': {
      en: '❌ Error',
      id: '❌ Gagal',
      ja: '❌ エラー',
      ar: '❌ خطأ',
      zh: '❌ 错误',
    },
    'file.count': {
      en: '{count} / {max} files',
      id: '{count} / {max} file',
      ja: '{count} / {max} ファイル',
      ar: '{count} / {max} ملف',
      zh: '{count} / {max} 个文件',
    },

    // ---- Buttons ----
    'btn.convert': {
      en: 'Convert',
      id: 'Konversi',
      ja: '変換',
      ar: 'تحويل',
      zh: '转换',
    },
    'btn.convertAll': {
      en: '🔄 Convert All',
      id: '🔄 Konversi Semua',
      ja: '🔄 すべて変換',
      ar: '🔄 تحويل الكل',
      zh: '🔄 全部转换',
    },
    'btn.converting': {
      en: '⏳ Converting…',
      id: '⏳ Mengonversi…',
      ja: '⏳ 変換中…',
      ar: '⏳ جارٍ التحويل…',
      zh: '⏳ 正在转换…',
    },

    // ---- Toolbar ----
    'toolbar.copy': {
      en: '📋 Copy',
      id: '📋 Salin',
      ja: '📋 コピー',
      ar: '📋 نسخ',
      zh: '📋 复制',
    },
    'toolbar.download': {
      en: '💾 Download',
      id: '💾 Unduh',
      ja: '💾 ダウンロード',
      ar: '💾 تنزيل',
      zh: '💾 下载',
    },
    'toolbar.downloadAll': {
      en: '📦 Download All',
      id: '📦 Unduh Semua',
      ja: '📦 すべてダウンロード',
      ar: '📦 تنزيل الكل',
      zh: '📦 全部下载',
    },
    'toolbar.clear': {
      en: '🗑️ Clear',
      id: '🗑️ Hapus',
      ja: '🗑️ クリア',
      ar: '🗑️ مسح',
      zh: '🗑️ 清除',
    },
    'toolbar.history': {
      en: '🕐 History',
      id: '🕐 Riwayat',
      ja: '🕐 履歴',
      ar: '🕐 السجل',
      zh: '🕐 历史',
    },
    'toolbar.wordWrap': {
      en: 'Word Wrap',
      id: 'Bungkus Kata',
      ja: '折り返し',
      ar: 'التفاف النص',
      zh: '自动换行',
    },

    // ---- Editor Labels ----
    'editor.markdown': {
      en: 'Markdown',
      id: 'Markdown',
      ja: 'Markdown',
      ar: 'ماركداون',
      zh: 'Markdown',
    },
    'editor.preview': {
      en: 'Preview',
      id: 'Pratinjau',
      ja: 'プレビュー',
      ar: 'معاينة',
      zh: '预览',
    },

    // ---- History Panel ----
    'history.title': {
      en: 'Recent Conversions',
      id: 'Konversi Terbaru',
      ja: '最近の変換',
      ar: 'التحويلات الأخيرة',
      zh: '最近转换',
    },
    'footer.source': {
      en: 'Source',
      id: 'Kode sumber',
      ja: 'ソースコード',
      ar: 'الشيفرة المصدرية',
      zh: '源代码',
    },
    'footer.privacy': {
      en: 'Privacy',
      id: 'Privasi',
      ja: 'プライバシー',
      ar: 'الخصوصية',
      zh: '隐私',
    },
    'history.clearAll': {
      en: 'Clear All',
      id: 'Hapus Semua',
      ja: 'すべて削除',
      ar: 'مسح الكل',
      zh: '清除全部',
    },
    'history.empty': {
      en: 'No conversions yet',
      id: 'Belum ada konversi',
      ja: '変換履歴がありません',
      ar: 'لا توجد تحويلات بعد',
      zh: '暂无转换记录',
    },

    // ---- URL Panel ----
    'url.placeholder': {
      en: 'https://example.com/article',
      id: 'https://contoh.com/artikel',
      ja: 'https://example.com/article',
      ar: 'https://example.com/article',
      zh: 'https://example.com/article',
    },
    'url.fetching': {
      en: '🔄 Fetching and converting…',
      id: '🔄 Mengambil dan mengonversi…',
      ja: '🔄 取得・変換中…',
      ar: '🔄 جارٍ الجلب والتحويل…',
      zh: '🔄 正在获取和转换…',
    },
    'url.success': {
      en: '✅ Converted successfully!',
      id: '✅ Berhasil dikonversi!',
      ja: '✅ 変換が完了しました！',
      ar: '✅ تم التحويل بنجاح!',
      zh: '✅ 转换成功！',
    },
    'url.timeout': {
      en: '❌ Request timed out',
      id: '❌ Permintaan timeout',
      ja: '❌ リクエストがタイムアウトしました',
      ar: '❌ انتهت مهلة الطلب',
      zh: '❌ 请求超时',
    },

    // ---- Toasts ----
    'toast.copied': {
      en: 'Copied to clipboard!',
      id: 'Disalin ke clipboard!',
      ja: 'クリップボードにコピーしました！',
      ar: 'تم النسخ إلى الحافظة!',
      zh: '已复制到剪贴板！',
    },
    'toast.copyFail': {
      en: 'Failed to copy',
      id: 'Gagal menyalin',
      ja: 'コピーに失敗しました',
      ar: 'فشل النسخ',
      zh: '复制失败',
    },
    'toast.nothingToCopy': {
      en: 'Nothing to copy',
      id: 'Tidak ada yang disalin',
      ja: 'コピーする内容がありません',
      ar: 'لا يوجد شيء للنسخ',
      zh: '没有可复制的内容',
    },
    'toast.nothingToDownload': {
      en: 'Nothing to download',
      id: 'Tidak ada yang diunduh',
      ja: 'ダウンロードする内容がありません',
      ar: 'لا يوجد شيء للتنزيل',
      zh: '没有可下载的内容',
    },
    'toast.downloaded': {
      en: 'Downloaded {name}',
      id: '{name} terunduh',
      ja: '{name} をダウンロードしました',
      ar: 'تم تنزيل {name}',
      zh: '已下载 {name}',
    },
    'toast.downloadedZip': {
      en: 'Downloaded {count} files as ZIP',
      id: '{count} file terunduh sebagai ZIP',
      ja: '{count} ファイルをZIPでダウンロードしました',
      ar: 'تم تنزيل {count} ملفات كـ ZIP',
      zh: '已下载 {count} 个文件为 ZIP',
    },
    'toast.downloadZipFail': {
      en: 'Failed to download ZIP',
      id: 'Gagal mengunduh ZIP',
      ja: 'ZIPのダウンロードに失敗しました',
      ar: 'فشل تنزيل ZIP',
      zh: '下载 ZIP 失败',
    },
    'toast.cleared': {
      en: 'Cleared all results',
      id: 'Semua hasil dihapus',
      ja: 'すべての結果をクリアしました',
      ar: 'تم مسح جميع النتائج',
      zh: '已清除所有结果',
    },
    'toast.historyCleared': {
      en: 'History cleared',
      id: 'Riwayat dihapus',
      ja: '履歴を削除しました',
      ar: 'تم مسح السجل',
      zh: '历史已清除',
    },
    'toast.invalidResponse': {
      en: 'Invalid server response',
      id: 'Respons server tidak valid',
      ja: 'サーバーの応答が無効です',
      ar: 'استجابة الخادم غير صالحة',
      zh: '服务器响应无效',
    },
    'toast.serverError': {
      en: 'Server error ({status})',
      id: 'Error server ({status})',
      ja: 'サーバーエラー ({status})',
      ar: 'خطأ في الخادم ({status})',
      zh: '服务器错误 ({status})',
    },
    'toast.networkError': {
      en: 'Network error — please try again',
      id: 'Error jaringan — silakan coba lagi',
      ja: 'ネットワークエラー — 再試行してください',
      ar: 'خطأ في الشبكة — حاول مرة أخرى',
      zh: '网络错误 — 请重试',
    },
    'toast.enterUrl': {
      en: 'Please enter a URL',
      id: 'Silakan masukkan URL',
      ja: 'URLを入力してください',
      ar: 'الرجاء إدخال رابط',
      zh: '请输入 URL',
    },
    'toast.maxFiles': {
      en: 'Maximum {max} files per batch',
      id: 'Maksimum {max} file per batch',
      ja: '最大 {max} ファイルまで',
      ar: 'الحد الأقصى {max} ملفات لكل دفعة',
      zh: '每批最多 {max} 个文件',
    },
    'toast.fileTooLarge': {
      en: '{name} is too large (max 50MB)',
      id: '{name} terlalu besar (maks 50MB)',
      ja: '{name} が大きすぎます (最大50MB)',
      ar: '{name} كبير جدًا (الحد 50MB)',
      zh: '{name} 太大（最大 50MB）',
    },
    'toast.fileEmpty': {
      en: '{name} is empty',
      id: '{name} kosong',
      ja: '{name} が空です',
      ar: '{name} فارغ',
      zh: '{name} 为空',
    },
    'toast.themeSwitch': {
      en: 'Switched to {theme} theme',
      id: 'Beralih ke tema {theme}',
      ja: '{theme} テーマに切り替えました',
      ar: 'تم التبديل إلى السمة {theme}',
      zh: '已切换到 {theme} 主题',
    },
    'toast.shortcutHint': {
      en: 'Keyboard shortcut detected!',
      id: 'Pintasan keyboard terdeteksi!',
      ja: 'キーボードショートカットを検出しました！',
      ar: 'تم اكتشاف اختصار لوحة المفاتيح!',
      zh: '已检测到键盘快捷键！',
    },

    // ---- Loading / Progress ----
    'loading.title': {
      en: 'Converting…',
      id: 'Mengonversi…',
      ja: '変換中…',
      ar: 'جارٍ التحويل…',
      zh: '正在转换…',
    },
    'loading.uploading': {
      en: 'Uploading files…',
      id: 'Mengunggah file…',
      ja: 'ファイルをアップロード中…',
      ar: 'جارٍ رفع الملفات…',
      zh: '正在上传文件…',
    },
    'loading.processing': {
      en: 'Processing results…',
      id: 'Memproses hasil…',
      ja: '結果を処理中…',
      ar: 'جارٍ معالجة النتائج…',
      zh: '正在处理结果…',
    },
    'loading.noResults': {
      en: 'No valid results to download',
      id: 'Tidak ada hasil valid untuk diunduh',
      ja: '有効な結果がありません',
      ar: 'لا توجد نتائج صالحة للتنزيل',
      zh: '没有有效的结果可下载',
    },
  },

  // ---- Public API ----
  get current() {
    return localStorage.getItem('markitdown-lang') || 'en';
  },

  t(key, vars) {
    const entry = this.strings[key];
    let text = entry ? (entry[this.current] || entry.en || key) : key;
    if (vars) {
      Object.keys(vars).forEach(k => { text = text.split('{' + k + '}').join(String(vars[k])); });
    }
    return text;
  },

  set lang(code) {
    localStorage.setItem('markitdown-lang', code);
    this.apply();
  },

  apply() {
    // Update all [data-i18n] elements
    document.querySelectorAll('[data-i18n]').forEach(el => {
      const key = el.getAttribute('data-i18n');
      const varsStr = el.getAttribute('data-i18n-vars');
      let vars = null;
      try { vars = varsStr ? JSON.parse(varsStr) : null; } catch (_) { /* malformed data-i18n-vars: leave vars unset */ }

      if (el.tagName === 'INPUT' && el.type === 'text') {
        el.placeholder = this.t(key, vars);
      } else if (el.tagName === 'INPUT' && el.type === 'url') {
        el.placeholder = this.t(key, vars);
      } else {
        el.innerHTML = this.t(key, vars);
      }
    });

    // Attribute translations
    document.querySelectorAll('[data-i18n-title]').forEach(el => {
      el.title = this.t(el.getAttribute('data-i18n-title'));
    });
    document.querySelectorAll('[data-i18n-aria-label]').forEach(el => {
      el.setAttribute('aria-label', this.t(el.getAttribute('data-i18n-aria-label')));
    });

    // Document language and direction (Arabic is right-to-left)
    const htmlLang = { en: 'en', id: 'id', ja: 'ja', ar: 'ar', zh: 'zh-CN' }[this.current] || 'en';
    document.documentElement.lang = htmlLang;
    document.documentElement.dir = this.current === 'ar' ? 'rtl' : 'ltr';

    // Update language selector
    const sel = document.getElementById('langSelector');
    if (sel) sel.value = this.current;

    // Trigger custom event for dynamic content
    document.dispatchEvent(new CustomEvent('i18n-updated', { detail: { lang: this.current } }));
  },
};
