# Berkontribusi ke Microdrama / Contributing to Microdrama

Terima kasih telah tertarik ikut mengembangkan **Microdrama**! Proyek ini dirancang agar siapa pun — sutradara AI, *prompt engineer*, *scriptwriter*, maupun developer Python — bisa ikut memperkaya ekosistem produksi video AI *live-action* lintas platform (**Antigravity, Gemini CLI, Claude Code, OpenAI Codex, Cursor, & MCP**).

---

## Prinsip Inti yang Wajib Dijaga (Core Invariants)

1. **Zero External Python Dependencies**: Seluruh modul di `assets/tools/` dan `assets/tools/microdrama_pkg/` **wajib menggunakan Python 3.10+ stdlib saja** (tanpa `pip` dependency eksternal).
2. **No Direct Media Generation**: Skill & CLI ini tidak memanggil API generator gambar/video/audio. Keluaran tetap berkas teks deterministik, paket ekspor JSON/SRT/VTT/EDL, dan studio HTML lokal.
3. **Model-Agnostic Prompt Core**: Sintaks khusus model (`@Element1`, `@Image1`, parameter UI) hanya boleh ada di *exporter/adapter* (`assets/tools/microdrama_pkg/exporters.py`) atau `references/model-profiles.md`, **bukan** di dalam blok prompt dasar.
4. **100% SHA-256 Plugin Parity**: Setiap perubahan pada `SKILL.md`, `assets/`, atau `references/` wajib disinkronkan ke `skills/microdrama/` melalui `python assets/tools/microdrama_cli.py sync-plugin`.

---

## Jalur Kontribusi Paling Mudah (Good First Contributions)

| Area Kontribusi | Berkas Target | Contoh Ide |
|---|---|---|
| **Adaptor Model AI Video Baru** | `assets/tools/microdrama_pkg/exporters.py` + `references/model-profiles.md` | Tambah target adaptor baru (mis. Hailuo, Vidu, Pika, Luma) di `EXPORT_TARGETS` |
| **Aturan Verifier Baru** | `assets/tools/check_prompts.py` | Tambah cek semantik baru (mis. deteksi klise bahasa Inggris/daerah atau aturan kesinambungan) |
| **Gejala Plot Hole Baru** | `assets/tools/dissect_video.py` | Tambah pola gejala #25+ ke `SYMPTOMS` dari temuan uji generate sungguhan |
| **Pack Genre / Premis Topik** | `assets/tools/topic_generator.py` | Tambah genre baru (mis. `sci-fi-lokal`, `horor-psikologis`, `komedi-satir`) ke `GENRE_CATALOG` & `_COMBO_POOLS` |
| **Proyek Benchmark Baru** | `assets/contoh/<slug-proyek>/` | Sumbangkan contoh microdrama/short movie lengkap yang lolos `check_prompts.py --strict` |
| **Fitur Live Studio v4.0** | `assets/tools/microdrama_pkg/studio_html.py` & `studio_server.py` | Peningkatan UX timeline, shortcut keyboard, atau pratinjau media lokal |
| **Terjemahan / Manual Gerbang** | `references/*.md` | Perjelas contoh *blocking*, *eyeline*, atau terjemahan bilingual |

---

## Alur Kerja Pengembangan Lokal (Local Dev Workflow)

```bash
# 1. Fork & clone repositori
git clone https://github.com/<username>/microdrama.git
cd microdrama

# 2. Buat branch fitur baru
git checkout -b feat/nama-fitur-anda

# 3. Cek kesehatan lingkungan
python assets/tools/microdrama_cli.py doctor

# 4. Jalankan seluruh unit & integration test
python -m unittest discover -s tests -v

# 5. Pastikan kedua proyek benchmark lolos 30-Point Verifier (--strict)
python assets/tools/check_prompts.py assets/contoh/alamat-yang-sama --strict
python assets/tools/check_prompts.py assets/contoh/unit-7 --strict

# 6. Sinkronkan paritas SHA-256 ke skills/microdrama/
python assets/tools/microdrama_cli.py sync-plugin
python assets/tools/microdrama_cli.py sync-plugin --check
```

---

## Standar Pull Request

- Sertakan pengujian unit baru di `tests/test_microdrama.py` untuk setiap fitur atau perbaikan bug.
- Pastikan seluruh cek GitHub Actions CI (`.github/workflows/ci.yml`) berstatus hijau pada Python 3.10, 3.12, dan 3.14.
- Gunakan pesan commit yang jelas (format *Conventional Commits* disarankan: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`).
