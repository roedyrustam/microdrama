## Ringkasan Perubahan / Summary

Jelaskan secara singkat apa yang diubah dan mengapa.

## Jenis Perubahan / Type of Change

- [ ] Bug fix (`fix:`)
- [ ] Fitur baru (`feat:`)
- [ ] Adaptor model / NLE export baru
- [ ] Aturan Verifier / Gejala Dissector / Genre Topik baru
- [ ] Dokumentasi / Proyek Benchmark (`docs:`)
- [ ] Refactor / Pengujian (`refactor:` / `test:`)

## Checklist Wajib Sebelum Merge

- [ ] Tetap **0 external Python dependencies** (Python 3.10+ stdlib only).
- [ ] `python -m unittest discover -s tests -v` seluruhnya lolos.
- [ ] `python assets/tools/check_prompts.py assets/contoh/alamat-yang-sama --strict` lolos.
- [ ] `python assets/tools/check_prompts.py assets/contoh/unit-7 --strict` lolos.
- [ ] `python assets/tools/microdrama_cli.py sync-plugin --check` lolos (`100% SHA-256 parity`).
- [ ] Tidak ada API key, token, atau berkas media biner besar yang ikut ter-commit.
