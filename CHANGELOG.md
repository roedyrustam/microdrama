# Changelog

## 4.1.1 — 2026-12-27 (Perbaikan Bug)

- **`sync` tidak lagi menghapus deskripsi properti** di blok `LOCATION` `prompt-video.md` saat ada set bertoken di atasnya.
- **`sync` tidak lagi melaporkan perubahan** yang hanya berupa beda pembungkusan baris; karakter backslash di `cast.md`/`set.md` kini disalin apa adanya.
- **`pyproject.toml` diperbaiki** (TOML tidak valid sehingga `pip install .` gagal); CI kini menguji instalasi paket.
- **`add-ep`** tidak lagi memasukkan placeholder `<nama>_sheet.png` ke daftar pakai ulang.
- **Live Studio**: cek `Host` juga pada `GET`/`HEAD` (DNS rebinding), `HEAD` tidak bisa membaca dotfile, body `/api/state` yang tidak valid ditolak dengan `400`.
- **MCP Server**: input stdio selalu UTF-8 (penting di Windows); pesan JSON-RPC non-objek tidak lagi membuat server berhenti.
- **`export-srt --fps`** menolak nilai nol/negatif.
- Tautan repo `microdarama` → `microdrama`, teks "30-Point" lama, dan berkas `__pycache__` yang ter-commit dibersihkan.

## 4.1.0 — 2026-12-12 (Google Flow Prominent-People & Historical Content Policy-Safe Engine)

**Penambahan engine kepatuhan kebijakan Google Flow (*Prominent People Policy* & konten sejarah) di seluruh pipeline: modul `policy_guard.py`, upgrade Verifier menjadi 32-poin, subperintah `policy-check`, adaptor ekspor `--target flow` dengan rencana pemecahan klip 4–8 detik, benchmark sejarah `kawat-1945`, genre `sejarah-fiksi`, gejala #25–#26, tool MCP #15, dan Studio UI v4.1.**

- **`assets/tools/microdrama_pkg/policy_guard.py` (Baru)**:
  - Deteksi otomatis konteks sejarah (`historical_mode: "auto"` dari `brief.md`/`konsep.md` atau override `.microdramarc.json`) serta kustomisasi `blocked_figures` & `allowed_names`.
  - Pemblokiran nama tokoh berpengaruh/sejarah nyata (Indonesia & global) di seluruh teks termasuk daftar `Avoid:`, frasa kemiripan wajah (`looks like`, `founding father`, `proklamator`, dll.) dengan *safe-negation masking*, serta kombinasi ikonografi pemimpin nyata (*iconic proxy*).
  - Peringatan keselamatan konten sejarah: gelar kekuasaan historis tanpa jangkar tokoh fiktif, pemicu kekerasan perang/simbol kebencian, risiko subjek anak `<18` tahun fotorealistik, dan perencanaan klip Google Flow Veo 3.1 per 4–8 detik (`plan_flow_clips`).
- **Verifier 30 → 32 Poin (`assets/tools/check_prompts.py`)**:
  - **Cek #31**: Audit kebijakan tokoh berpengaruh Google Flow pada `cast.md`, `epNN/prompt-aset.md`, dan `epNN/prompt-video.md`.
  - **Cek #32**: Keselamatan konten sejarah & batas klip 8 detik saat `target_model == "flow"`.
- **Adaptor Ekspor `--target flow` & CLI `policy-check`**:
  - `microdrama_cli.py policy-check <folder> [--target flow|veo31|generic] [--historical] [--json] [--strict]`.
  - `microdrama_cli.py export <folder> --target flow` menghasilkan `flow_clip_plan` (4–8s *Ingredients-to-Video* & *Scene Extend*), `policy_audit`, dan ringkasan `google_flow_policy` di `microdrama.export.v2`.
- **Live Studio v4.1, MCP Server (15 Tools), Dissector (26 Gejala), & Topic Generator**:
  - `board.html` v4.1 menampilkan lencana **Flow Policy Safety** dan badge **Mode Sejarah Aman**, dropdown adaptor `FLOW`, serta endpoint `GET /api/policy-check`.
  - `microdrama_mcp.py` menambah tool ke-15 `microdrama_policy_check`; `dissect_video.py` menambah Gejala #25 & #26; `topic_generator.py` menambah genre `sejarah-fiksi`.
- **Benchmark Sejarah & Manual Baru**:
  - `assets/contoh/kawat-1945/` (drama sejarah era 1945 berdurasi 24 detik = 3 × 8s klip Google Flow, lolos penuh 32 cek `--strict` & `policy-check`).
  - `references/google-flow-policy.md` serta pembaruan `references/model-profiles.md`, `cast.md`, `prompt-aset.md`, `prompt-video.md`, `verifikasi.md`, `SKILL.md`, dan seluruh rules.

## 4.0.0 — 2026-12-12 (Modular Engine, 30-Point Verifier, Live Studio v4.0, NLE Export & MCP Server v2)

**Transformasi penuh seluruh 4 fase: modularisasi paket `microdrama_pkg`, perbaikan bug kritis `.microdramarc.json`/`pyproject.toml`/`sync --dry-run`, Verifier 30-Poin, Live Studio v4.0 interaktif & ter-hardening, ekspor SRT/WebVTT/EDL + profil `VOICE:`, Dissector v2 (freeze-frame & Whisper), MCP Server v2 (14 tools + resources + prompts), Topic Generator kombinatorial (ID/EN), test suite & GitHub Actions CI.**

- **Fase 1 — Stabilisasi & Perbaikan Kritis**:
  - **`.microdramarc.json` Terhubung Penuh**: `durasi_min`, `durasi_maks`, `max_wps`, `max_sentence_words`, `shot_mode`, `target_model`, dan `max_prompt_chars` kini diterapkan penuh di `check_prompts.py` dan `board.html`.
  - **Perbaikan Packaging `pyproject.toml`**: Menambahkan `assets/template/` dan `references/` sebagai `package-data` dengan resolusi `importlib.resources` agar `pip install .` / `uvx microdrama` berjalan 100% di luar repo.
  - **`sync --dry-run` In-Memory Murni**: Menghapus pola *write-then-revert* yang menyentuh disk; kini pure in-memory dengan opsi `--diff` (*unified diff*).
  - **Parser Terpadu & Pengurutan Numerik**: Menyatukan regex dialog (kutip lurus/lengkung & nama campuran) serta pengurutan episode numerik (`ep01..ep10`) di `microdrama_pkg/parser.py`.
- **Fase 2 — Modularisasi & Live Studio v4.0**:
  - **Paket `assets/tools/microdrama_pkg/`**: Memecah monolit `microdrama_cli.py` (1.971 → ~440 baris) menjadi `parser.py`, `sync_engine.py`, `exporters.py`, `studio_html.py`, `studio_server.py`, dan `plugin_sync.py` (tetap 0 dependensi eksternal).
  - **Live Studio v4.0 (`board.html` + `serve`)**: Toolbar interaktif otomatis saat dibuka via `serve` (*Sync Bible*, *Re-Check 30-Poin*, *Rebuild Board*, *Unduh Export JSON*), **Model Target Switcher** langsung di UI, persistensi status ke `.microdrama-state.json` (`/api/state`), pratinjau `.mp4` & *contact sheet* `dissect/`, serta tampilan profil `VOICE:` di kartu Cast.
  - **Hardening `StudioHandler`**: Validasi `Host`/`Origin` localhost pada semua `POST` dan pemblokiran akses statis ke *dotfiles* (`403`).
- **Fase 3 — Verifier 30-Poin, NLE Export, Dissector v2, MCP v2 & Topic Generator v2**:
  - **Verifier 25 → 30 Poin (`check_prompts.py`)**: Menambah cek anggaran karakter per model target (#26), deteksi aset yatim / *orphan assets* (#27), heuristik sumbu 180° / *screen direction* (#28), validasi rantai keyframe `[frame_<slug>]` (#29), dan konsistensi profil `VOICE:` di `cast.md` (#30).
  - **Ekspor NLE & Voice (`export-srt --format srt|vtt|edl`)**: Pemecahan multi-kalimat proporsional per kata, dukungan **WebVTT (`.vtt`)**, **CMX 3600 EDL (`.edl`)** untuk DaVinci Resolve/Premiere/CapCut, dan penyertaan profil `voice` di `microdrama.export.v2`.
  - **Dissector v2 (`dissect_video.py`)**: Deteksi *freeze-frame* otomatis (`ffmpeg freezedetect`) dan `--verify-dialogue` (Whisper *word-overlap* & deteksi halusinasi dialog Gejala #24).
  - **MCP Server v2 (`microdrama_mcp.py`)**: 14 tools (+ `microdrama_dissect_analyze`, `microdrama_branch`, `microdrama_promote`), **MCP Resources** (`microdrama://references/*`, `microdrama://templates/*`), dan **MCP Prompts** untuk 7 Gerbang.
  - **Topic Generator v2 (`topic_generator.py`)**: Mesin kombinatorial (*Archetype × Anomaly × Setting × Clock × Twist*), dukungan bahasa `--lang id|en`, dan kerangka *episode arc* (`--episodes N`).
- **Fase 4 — Quality Engineering & CI/CD**:
  - Menambahkan suite pengujian komprehensif `tests/test_microdrama.py` dan `.github/workflows/ci.yml` (matrix Python 3.10–3.14 × Linux/Windows/macOS).

## 3.0.0 — 2026-12-02 (Zero-Dep MCP Server, 2026 Multi-Model Exporter, Live Studio v3.0 & Security Hardening)

**Peningkatan arsitektur penuh: MCP Server stdlib tanpa dependensi, adaptor ekspor multi-model 2026, Live Local Studio (`serve`), ekspor SRT lip-sync, dukungan Keyframe Chaining & Single-Shot I2V, packaging `pyproject.toml`, dukungan penuh Claude Code & Cursor, serta perbaikan keamanan & bug kritis.**

- **Keamanan & Perbaikan Bug Kritis (P0/P1)**:
  - **`assets/tools/repo_topics.py`**: Menghapus eksekusi PowerShell (`-ExecutionPolicy Bypass`) yang rentan *command injection* dan kebocoran token `Bearer` pada argumen proses OS; beralih 100% ke Python stdlib `urllib.request` dengan validasi regex `owner`/`repo` dan sinkronisasi penuh field `homepage`.
  - **`assets/tools/microdrama_cli.py`**: Memperbaiki bug `init --genre` (menulis `30 detik`, menghitung rata-rata rubrik dinamis), memperbaiki pemetaan *risk badge* scene-lokal vs episode-global di `board.html`, memperbaiki `status --strict`, menghilangkan `SyntaxWarning` Python 3.12+ (`/\s+/`), memperbaiki pengurutan numerik episode di `add-ep`, dan menambah `sync --dry-run`.
  - **`assets/tools/check_prompts.py`**: Memperbaiki celah rubrik placeholder `<n>`, regex durasi fleksibel, deteksi kamera lintas pergantian set di `naskah.md`, dukungan tanda kutip lengkung & nama campuran di dialog, pencegahan false-positive `"no scar"` dan duplikasi error tanda wajah, serta dukungan `.microdramarc.json` (`shot_mode: "single"`) dan token keyframe `[frame_<slug>]`.
  - **`assets/tools/dissect_video.py`**: Memperbaiki `branch` pada `-v2.md` agar menghasilkan `-v3.md`, menambah `--threshold`, laporan *cut-timestamp drift*, `--burn-timecode`, pengecekan return code `ffmpeg`, dan output `--json`.
  - **`assets/tools/topic_generator.py`**: Menambah `--seed` deterministik, sintesis remix twist saat `--count > pool`, `compute_rubric_average()`, dan perbaikan typo.
- **Fitur Produksi AI Video 2026 & Studio v3.0**:
  - **Multi-Target Exporter (`export --target`)**: Skema `microdrama.export.v2` mendukung `generic`, `kling` (`@Element1..N`), `seedance` (`@Image1..N`), `veo31` (*Ingredients-to-Video*), `sora2` (*Storyboard Cards*), `runway` (Gen-4.5), dan `comfyui` (Wan 2.2/2.5 & LTX-2).
  - **SRT Dialogue Timing Export (`export-srt`)**: Menghasilkan berkas `.srt` per episode dari `naskah.md` untuk workflow hybrid TTS/voice-cloning + Lip-Sync.
  - **Live Local Studio (`serve`) & `board.html` v3.0**: Server lokal stdlib (`http.server`) dengan API `/api/status`, `/api/check`, `/api/sync`, `/api/rebuild`; `board.html` dilengkapi tombol **Salin Positive-Only**, fallback clipboard `file://`, pratinjau gambar aset lokal, dan checklist progres `localStorage`.
  - **Unified CLI (`dissect` & `doctor`)**: Integrasi `dissect_video.py` langsung ke `microdrama_cli.py dissect` dan preflight checker `microdrama_cli.py doctor`.
  - **`references/model-profiles.md`**: Diperbarui untuk Veo 3.1, Runway Gen-4.5 & Act-Two, Sora 2, Wan 2.2/2.5/2.6, LTX-2, Vidu Q2, dan Hailuo 02.
- **Ekosistem MCP & Multi-Platform Packaging**:
  - **`assets/tools/microdrama_mcp.py` (Baru)**: Server MCP (stdio JSON-RPC 2.0) zero-dependency yang mengekspos 11 tool Microdrama secara native.
  - **`pyproject.toml` (Baru)**: Packaging Python PEP 621 dengan entry point `microdrama`, `microdrama-check`, `microdrama-dissect`, dan `microdrama-mcp`.
  - **Dukungan Penuh Claude Code & Cursor**: Penambahan `CLAUDE.md`, `.cursor/rules/microdrama.mdc`, sinkronisasi global ke `~/.claude/skills/microdrama`, serta penyatuan versi `3.0.0` dan URL `microdarama` di seluruh manifest.

## 2.2.0 — 2026-11-16 (Automated Topic Generator & GitHub Repository Optimization)

**Otomatisasi pembuatan topik cerita microdrama vertikal, sinkronisasi topics GitHub repository via REST API, dan optimasi menyeluruh konfigurasi repo.**

- **`assets/tools/topic_generator.py` & CLI `generate-topic` (Baru)**:
  - Generator topik cerita microdrama vertikal otomatis mencakup 5 genre utama (*balas-dendam*, *misteri-urban*, *identitas-rahasia*, *thriller-survival*, *romansa-konflik*).
  - Menghasilkan judul, logline, audio hook (0-3s), visual hook (0-3s), premis 3 baris, profil tokoh, set lokasi, dan pra-skor rubrik 7-poin.
  - Subperintah `init --genre <nama_genre>`: menginisialisasi proyek baru dan langsung mengisi `brief.md` dan `konsep.md` secara otomatis tanpa placeholder kosong.
- **`assets/tools/repo_topics.py` & CLI `repo-topics` (Baru)**:
  - Otomatisasi pengecekan (`--check`) dan sinkronisasi (`--sync`) 20 topics kurasi, deskripsi, dan homepage repository GitHub via REST API.
  - Dukungan fallback cerdas (urllib, Windows PowerShell `Invoke-RestMethod`, dan curl) serta deteksi token otomatis melalui `GITHUB_TOKEN`/`GH_TOKEN` dan git credential helper.
- **Optimasi Repository & CI/CD**:
  - Penambahan `.gitattributes` untuk normalisasi line-ending lintas platform (LF/CRLF).
  - Ekspansi `.gitignore` untuk cakupan komprehensif artifact build, cache, test coverage, virtualenv, dan temporary OS/IDE files.
  - Penambahan 3 pengujian unit baru di `tests/test_microdrama.py` (total 21 pengujian berstatus `OK`).

## 2.1.0 — 2026-11-16 (Director Subagent, Gate Inspector, JSON Export & Studio v2.1)

**Orkestrasi subagen spesialis, inspeksi kesiapan Gerbang 0–7, paket ekspor adaptif multi-model, dan Studio Produksi HTML v2.1.**

- **`agents/microdrama-director.md` (Baru)**:
  - Menambahkan definisi subagen native Antigravity/Claude **`microdrama-director`** dengan aturan 7 Gerbang, 3 Persetujuan Wajib, Zero-Default Brief, dan 14 Aturan Keras, serta tersinkronisasi ke instalasi global lewat `sync-plugin --global`.
- **`assets/tools/microdrama_cli.py` (`status`, `export`, & `board.html` v2.1)**:
  - **`status <folder> [--json] [--strict]`**: Mengevaluasi kesiapan proyek di seluruh Gerbang 0–7 (`PASS` / `PENDING` / `ERROR`) dan menunjukkan gerbang berikutnya tanpa memodifikasi berkas.
  - **`export <folder> [--out <path>] [--stdout]`**: Menghasilkan paket JSON terstruktur (`microdrama.export.v1`) berisi pemisahan `positive_prompt` vs `negative_prompt` (`Avoid:`), pemetaan slot lampiran 1-based (`@Element1..N`), varian `prompt_element_mode`, serta metrik pacing dialog (`words`, `wps` kata/detik) per shot.
  - **`board.html` v2.1**: Menambahkan kolom **`WPS`** dengan peringatan visual amber saat `> 3,2 k/d`, tombol **`Salin Negative (Avoid)`** di kartu aset, lencana slot 1-based (`#1 file [token] (@Element1)`) + tombol **`Salin Mode @Element`** di kartu scene, serta panel pencarian interaktif **Diagnosa Cepat 24 Gejala Plot Hole** (`dissect_video.SYMPTOMS`).
  - Memperbarui `sync-plugin` agar menyinkronkan folder `agents/` serta memperbaiki mekanisme salin JavaScript agar memakai `textContent` pada blok tersembunyi.
- **`tests/test_microdrama.py`**: Menambahkan pengujian unit untuk subperintah `status`, `export`, fitur Studio v2.1, dan keberadaan `agents/microdrama-director.md`.

## 2.0.0 — 2026-11-16 (Sovereign Precision Edition)

**Rekonstruksi presisi penuh dengan verifikasi otomatis 25 poin, sinkronisasi lintas berkas, studio produksi HTML interaktif, dan tool bedah video pasca-generate.**

- **`assets/tools/check_prompts.py` (Upgrade 12 → 25 Cek)**:
  - Menambahkan detektor otomatis **tabrakan posisi kamera berurutan** di `naskah.md` maupun `SHOT BREAKDOWN` `prompt-video.md`.
  - Menambahkan verifikasi **paritas `naskah.md` ↔ `prompt-video.md`** (jumlah scene, durasi per scene, dan penomoran shot).
  - Menambahkan **detektor angka mentah & pacing bicara** di baris dialog (maks. 3,2 kata/detik untuk menjaga lip-sync tetap alami).
  - Menambahkan **pemindai klise otomatis** (dialog sinetron Indonesia, deskripsi klise, dan kata kosong bahasa Inggris) lintas `konsep.md`, `naskah.md`, dan `prompt-video.md`.
  - Menambahkan **detektor tanda wajah tanpa fungsi cerita** (mencegah luka/tahi lalat/tato lolos ke prompt kecuali ada bagian `Tanda wajah karena cerita:` di `cast.md`).
  - Menambahkan **detektor kontaminasi kata orang di shot celah/kaca**, **detektor kontras ketiadaan benda**, **validasi anti-sinkronisasi figuran** di `MOVEMENT NOTE`, **validasi rubrik `konsep.md`**, dan **audit reuse aset lintas episode**.
  - Menambahkan opsi `--json` dan `--strict` dengan dukungan UTF-8 native di Windows.
- **`assets/tools/microdrama_cli.py` (Baru)**:
  - Subperintah `init`, `add-ep`, `sync` (sinkronisasi otomatis blok `cast.md`/`set.md` dan baris `Lampirkan:`), `check`, dan `board`.
  - `board` menghasilkan **`board.html`**: Studio Produksi lokal mode gelap dengan visualisasi timeline shot, penanda risiko, lencana lampiran gambar referensi, status checker langsung, dan tombol salin prompt bersih sekali klik.
- **`assets/tools/dissect_video.py` (Baru)**:
  - Subperintah `diagnose` (kueri matriks 24 gejala → penyebab → perbaikan 1–2 kalimat), `analyze` (analisis titik potong `ffmpeg` & pembanding timecode `SHOT`), `branch`, dan `promote` untuk siklus perbaikan `-v2.md`, `-v3.md`.
- **`references/model-profiles.md` (Baru)**:
  - Panduan penerapan model-agnostik untuk Kling 3.0/4.0, Seedance 2.0, Veo 3, Sora 2, Runway Gen-4, Wan 2.6, GPT Image 2.5, dan Flux 2 tanpa mengotori isi blok prompt.
- **`references/konsep.md` & `references/copywriting.md` (Diperkaya)**:
  - Menambahkan hukum **sumbu 180 derajat & vektor eyeline** serta anggaran kata per detik untuk akurasi lip-sync AI video.
- **`assets/contoh/unit-7/` (Baru)**:
  - Melengkapi contoh "Unit 7" menjadi satu proyek utuh yang lolos penuh `check_prompts.py`, sembari tetap mempertahankan berkas lepas di `assets/contoh/`.
- **Dokumentasi Arsitektur**: Menambahkan `PRD.md`, `ERD.md`, `DOCUMENTATION.md`, dan suite pengujian otomatis `tests/test_microdrama.py`.

## 1.3.0 — 2026-11-12

**Tokoh tanpa tanda di wajah.** Bentuk panjang tokoh tidak lagi wajib memuat "satu ciri unik".
- `references/cast.md`: daftar wajib tinggal enam hal; bagian baru "Tanpa tanda di wajah".
- Template `cast.md`: slot ciri unik dihapus.
- Contoh `Unit 7`: luka Rafa dan tahi lalat Bu Dian dihapus; contoh `alamat-yang-sama`: tahi lalat Adit dan Ibu tetap sebagai pengecualian cerita.

## 1.2.0 — 2026-10-31

**Pelajaran dari empat uji generate sungguhan.**
- Blok opsional `CONTINUITY` di antara `LOCATION` dan `AUDIO`.
- Peta referensi di awal `LOCATION` dan tag lokasi di tiap baris `SHOT` untuk scene multi-plate.
- Shot lewat celah/kaca tanpa kata orang; ketiadaan benda sebagai permukaan rata.
- Tabel shot berisiko di gerbang 4 dan loop perbaikan pasca-generate di `references/verifikasi.md`.

## 1.1.0 — 2026-10-31

**Hasil uji jalan dengan proyek "Alamat yang Sama"** — microdrama 3 episode × 30 detik.
- Brief menjadi dua kartu tanya; beat tanpa teks; properti berulang; `assets/tools/check_prompts.py`.

## 1.0.0 — 2026-10-31

Rilis pertama. Tujuh gerbang dengan tiga persetujuan, tiga preset, cast bible panjang & pendek, sheet 3 panel, prompt 11 blok, template, dan contoh "Unit 7".
