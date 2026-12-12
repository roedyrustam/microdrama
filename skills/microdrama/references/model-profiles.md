# Model Profiles — Panduan Deployment Model-Agnostik (2026 Edition)

**Aturan Keras:** Jangan pernah menulis sintaks khusus model, rasio (`9:16`), durasi parameter (`--duration 10`), atau nama berkas (`.png`) di dalam blok kode prompt di `prompt-aset.md` dan `prompt-video.md`.

Gunakan tabel di bawah ini untuk memandu **user** saat men-copy-paste keluaran Microdrama (atau mengekspor paket adaptif lewat `microdrama_cli.py export <folder> --target <model>`) ke UI atau API model AI gambar dan AI video pilihannya.

---

## 1. AI Gambar (Untuk Gerbang 5 — `prompt-aset.md`)

| Model Gambar | Pengaturan Rasio Disarankan | Cara Menggunakan Prompt Microdrama | Catatan Penting |
|---|---|---|---|
| **GPT Image 2.5 / ChatGPT Images** | `16:9` (atau `3:2`) untuk sheet 3/4-panel; sesuai target adegan untuk plate | Paste isi blok prompt mentah-mentah | Sangat patuh pada label teks `label reading <NAMA>` dan instruksi panel terpisah |
| **Flux 2 Pro / Flux Kontext** | `16:9` untuk sheet; `3:2` / `16:9` untuk set plate & keyframe | Gunakan tombol **Salin Positive-Only** dan **Salin Negative (Avoid)** di `board.html` bila UI memisahkan kolom negative prompt | Cek kesamaan wajah kiri-tengah-kanan sebelum menyimpan sebagai `<nama>_sheet.png` |
| **Midjourney v7** | Tambahkan `--ar 16:9` **di UI / akhir bar saat generate**, bukan di berkas teks | Pindahkan isi `Avoid:` ke `--no ...` pada bar Discord/Web UI | Pastikan `--stylize` rendah (`50–100`) agar warna tidak berlebihan dan tetap datar untuk sheet |
| **Google Imagen 4 / Nano Banana (Google Flow)** | `16:9` untuk sheet, `16:9` atau `9:16` untuk set plate | Paste blok prompt langsung; wajib lolos `policy-check` sebelum generate | **Patuh Kebijakan Tokoh Berpengaruh:** Dilarang menyebut nama tokoh sejarah/politik nyata (termasuk di `Avoid:`) atau frasa kemiripan (`looks like`). Untuk konten sejarah, gunakan saksi fiktif biasa (`Original fictional period character, ordinary non-famous face, not based on any real historical or public figure.`) — lihat `references/google-flow-policy.md`. |

---

## 2. AI Video Multishot, I2V Keyframe & Audio Native (Untuk Gerbang 6 — `prompt-video.md`)

| Model Video | Batas Durasi / Klip | Target Export CLI | Cara Melampirkan `[gambar_x]` / `[frame_x]` | Catatan Perilaku Model & Mitigasi Microdrama |
|---|---|---|---|---|
| **Kling 4.0 / Kling 3.0** | 5–30 detik (optimal 10–15s / 30s multishot) | `--target kling` | Unggah semua berkas di `Lampirkan:` sebagai *Elements / Reference Images*, ikat ke `@Element1..N` (pakai tombol **Salin Mode @Element** di `board.html`) | Kuat menjaga wajah dari sheet 3/4-panel; sensitif terhadap dua plate lokasi dalam satu klip → **wajib Triad Lokasi Ganda** |
| **Seedance 2.0** | 5–30 detik | `--target seedance` | Unggah berkas di `Lampirkan:` ke slot `@Image1..N` (dan `@Audio1` untuk referensi suara bila diperlukan) | Menangani perpindahan kamera cepat dengan baik; blok `MOVEMENT NOTE` krusial untuk memecah sinkronisasi figuran |
| **Google Flow (Veo 3.1)** | 4–8 detik per generate (*Ingredients-to-Video*, *First/Last Frame*, & *Scene Extend* berantai hingga 30s) | `--target flow` (atau `--target veo31`) | Unggah sheet/plate sebagai *Ingredients* dan optional `[frame_<slug>]` sebagai *First/Last Frame* | **Kebijakan Tokoh Berpengaruh & Konten Sejarah:** Gunakan `policy-check <folder> --target flow` agar bebas nama/kemiripan tokoh nyata dan tetap di bawah 8s/klip (`flow_clip_plan`); audio & dialog native paling akurat saat angka dieja sebagai kata dan pacing ≤ 2,8 kata/detik |
| **Sora 2** | 5–20 detik / *Storyboard Mode* & *Cameos* | `--target sora2` | Unggah berkas referensi ke *Asset Library* / *Cameos*, petakan tiap `SHOT` ke kartu *Storyboard* | Suka memperhalus bayangan jika `LIGHTING` terlalu umum — selalu sertakan suhu Kelvin dan *negative fill* |
| **Runway Gen-4.5 / Gen-4 Turbo & Act-Two** | 5–10 detik per generasi | `--target runway` | Gunakan set plate atau composed keyframe `[frame_<slug>]` sebagai *First Frame* dan sheet sebagai *Character Reference*; gunakan **Act-Two** untuk transfer ekspresi wajah | Untuk episode 30s, pecah menjadi `10+10+10` atau aktifkan `.microdramarc.json` `"shot_mode": "single"` untuk klip tunggal 5–8s |
| **Wan 2.2 / 2.5 / 2.6 (MoE, S2V, VACE)** | 5–15 detik (lokal/ComfyUI/cloud) | `--target comfyui` | Lampirkan *Subject Sheet*, *Background Plate*, atau keyframe I2V; pakai **Wan S2V** + berkas `.srt` dari `export-srt` untuk hybrid lip-sync | Wajib menjaga penutup `no freeze frame, no fade to black` agar akhir gerakan tidak melambat kaku |
| **LTX-2 (Open-Weights Audio-Video)** | 5–15 detik | `--target comfyui` | Kondisi keyframe + audio-video native via ComfyUI | Sangat responsif terhadap deskripsi pencahayaan fisik dan ritme kamera yang eksplisit |
| **Vidu Q2 / Hailuo 02** | 5–10 detik | `--target generic` | Unggah sheet karakter & set plate pada slot *Multiple Subject Reference* | Cocok untuk adegan dialog 2-tokoh jarak dekat berdurasi pendek dengan konsistensi kostum tinggi |

---

## 3. Mode Single-Shot I2V & Keyframe Chaining (`[frame_<slug>]`)

Untuk kreator yang memilih alur **Single-Shot I2V** (1 klip = 1 shot 5–10 detik dengan kontrol penuh lewat *First-Frame / Last-Frame*):
1. Buat berkas `.microdramarc.json` di akar folder proyek:
   ```json
   { "shot_mode": "single" }
   ```
2. Jika mengunci bingkai awal/akhir, lampirkan berkas `<slug>_frame.png` (atau `<slug>_keyframe.png`) di baris `Lampirkan:` dan rujuk dengan token `[frame_<slug>]` di dalam prompt. Verifikator 25-poin memvalidasi bijeksi token keyframe secara otomatis.

## 4. Workflow Hybrid Voice / Lip-Sync (SRT Export)

Jika dialog bahasa Indonesia / logat daerah memerlukan akurasi suara mutlak:
1. Kunci karakter suara di `cast.md` (blok opsional `VOICE:` — timbre, usia vokal, tempo, logat, jarak mikrofon).
2. Ekspor timing sheet `.srt` dari naskah:
   ```bash
   python assets/tools/microdrama_cli.py export-srt <folder_proyek>
   ```
3. Gunakan berkas `srt/epNN.srt` sebagai patokan perekaman/TTS (ElevenLabs/Cartesia) lalu sinkronkan bibir memakai Kling Lip-Sync, Wan S2V, atau Runway Act-Two.
