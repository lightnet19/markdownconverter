# Third-party notices

This project (GPL-3.0, see `LICENSE`) is built on, and ships or installs, the software below.
Licence texts are in each project's repository and in the installed packages' `*.dist-info` folders.

## Core engine

- **MarkItDown** by Microsoft Corporation, MIT License: <https://github.com/microsoft/markitdown>. Used as an unmodified library (pinned in `backend/requirements.txt`). This project is an independent web front end and API around it and is not affiliated with or endorsed by Microsoft.

## Vendored browser libraries (`frontend/vendor/`)

| Library | Licence |
|---|---|
| marked (MarkedJS, Christopher Jeffrey) | MIT |
| DOMPurify (Cure53 and contributors) | Apache-2.0 or MPL-2.0 (dual) |

## Fonts (`frontend/fonts/`)

Inter (The Inter Project Authors) and Fira Code (The Fira Code Project Authors): SIL Open Font License 1.1.

## Python dependencies (hash-locked)

| Package | Version | Licence (from package metadata) | Included in |
|---|---|---|---|
| annotated-doc | 0.0.7 | MIT | runtime |
| annotated-types | 0.8.0 | MIT | runtime |
| anyio | 4.16.0 | MIT | runtime |
| azure-ai-contentunderstanding | 1.2.0b3 | MIT | runtime |
| azure-ai-documentintelligence | 1.0.2 | MIT License | runtime |
| azure-core | 1.41.0 | MIT | runtime |
| azure-identity | 1.27.1 | MIT | runtime |
| beautifulsoup4 | 4.15.0 | MIT License | runtime |
| certifi | 2026.11.20 | MPL-2.0 | runtime |
| cffi | 2.1.1 | MIT-0 | runtime |
| charset-normalizer | 3.5.3 | MIT | runtime |
| click | 8.5.1 | BSD-3-Clause | runtime |
| cobble | 0.1.4 | BSD License | runtime |
| cryptography | 51.0.1 | Apache-2.0 OR BSD-3-Clause | runtime |
| defusedxml | 0.7.1 | PSFL | runtime |
| et-xmlfile | 2.0.0 | MIT | runtime |
| fastapi | 0.168.0 | MIT | runtime |
| flatbuffers | 26.12.11 | Apache 2.0 | runtime |
| h11 | 0.16.0 | MIT | runtime |
| httpcore2 | 2.18.1 | BSD-3-Clause | OCR build only |
| httptools | 0.9.0 | MIT | runtime |
| httpx2 | 2.18.1 | BSD-3-Clause | OCR build only |
| idna | 3.22 | BSD-3-Clause | runtime |
| isodate | 0.7.2 | BSD License | runtime |
| jiter | 0.19.0 | MIT | OCR build only |
| lxml | 6.2.1 | BSD-3-Clause | runtime |
| magika | 1.0.3 | Apache-2.0 | runtime |
| mammoth | 1.13.1 | BSD-2-Clause | runtime |
| markdownify | 1.2.4 | MIT License | runtime |
| markitdown | 0.1.10 | MIT | runtime |
| markitdown-ocr | 0.1.3 | MIT | OCR build only |
| msal | 1.40.0 | MIT | runtime |
| msal-extensions | 1.3.1 | MIT License | runtime |
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | runtime |
| olefile | 0.47 | BSD | runtime |
| onnxruntime | 1.32.0 | MIT License | runtime |
| openai | 3.68.0 | Apache-2.0 | OCR build only |
| openpyxl | 3.1.5 | MIT | runtime |
| opentelemetry-api | 1.46.1 | Apache-2.0 | runtime |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause | runtime |
| pandas | 3.1.2 | BSD-3-Clause | runtime |
| pdfminer-six | 20260107 | MIT | runtime |
| pdfplumber | 0.11.11 | MIT License | runtime |
| pebble | 5.2.3 | LGPL | runtime |
| pillow | 13.0.0 | MIT-CMU | runtime |
| protobuf | 7.37.0 | BSD-3-Clause | runtime |
| pycparser | 3.12 | BSD-3-Clause | runtime |
| pydantic | 2.14.4 | MIT | runtime |
| pydantic-core | 2.50.5 | MIT | runtime |
| pydub | 0.25.1 | MIT | runtime |
| pyjwt | 2.15.1 | MIT | runtime |
| pymupdf | 1.28.2 | Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License | OCR build only |
| pypdfium2 | 5.15.2 | BSD-3-Clause, Apache-2.0, dependency licenses | runtime |
| python-dateutil | 4.0.0 | BSD-3-Clause | runtime |
| python-docx | 1.2.0 | MIT | OCR build only |
| python-dotenv | 1.2.4 | BSD-3-Clause | runtime |
| python-multipart | 0.0.34 | Apache-2.0 | runtime |
| python-pptx | 1.0.2 | MIT | runtime |
| pyyaml | 6.0.4 | MIT | runtime |
| requests | 2.34.2 | Apache-2.0 | runtime |
| sniffio | 1.3.1 | MIT OR Apache-2.0 | OCR build only |
| soupsieve | 4.1.5 | MIT | runtime |
| speechrecognition | 3.18.0 | BSD-3-Clause | runtime |
| starlette | 1.10.0 | BSD-3-Clause | runtime |
| truststore | 0.10.5 | MIT | OCR build only |
| typing-extensions | 4.16.0 | PSF-2.0 | runtime |
| typing-inspection | 0.4.5 | MIT | runtime |
| tzdata | 2026.6 | Apache-2.0 | runtime |
| urllib3 | 2.8.0 | MIT | runtime |
| uvicorn | 0.56.0 | BSD-3-Clause | runtime |
| uvloop | 0.24.0 | MIT License | runtime |
| watchfiles | 1.3.0 | MIT | runtime |
| websockets | 17.4 | BSD-3-Clause | runtime |
| xlrd | 2.0.2 | BSD | runtime |
| xlsxwriter | 3.3.5 | BSD-2-Clause | runtime |
| youtube-transcript-api | 1.2.6 | MIT | runtime |

## Packages with copyleft terms

These are used unmodified as libraries. The licence text printed is what the package declares; check the
project itself for the exact version of a licence (e.g. LGPL-2.1 vs 3.0).

- **certifi 2026.11.20**: MPL-2.0 (runtime).
- **pebble 5.2.3**: LGPL (runtime).
- **pymupdf 1.28.2**: Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License (OCR build only).

