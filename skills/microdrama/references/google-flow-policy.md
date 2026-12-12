# Google Flow Policy Guard — Panduan Konten Sejarah & Kebijakan Tokoh Berpengaruh

Panduan ini memastikan seluruh prompt gambar (*Imagen 4 / Nano Banana*) dan prompt video (*Veo 3.1* / **Google Flow**) yang dihasilkan Microdrama **tidak pernah ditolak** oleh kebijakan *"pembuatan gambar tokoh berpengaruh"* (*Prominent People Policy*) atau kebijakan sensitivitas sejarah Google Flow — tanpa mengurangi ketajaman sinematis maupun keaslian suasana zaman.

> **Prinsip Etika & Kepatuhan Mutlak:** Microdrama tidak pernah mengakali atau melakukan *bypass* filter keamanan dengan ejaan samaran (*typosquatting*), kode rahasia, atau penyamaran wajah tokoh nyata. Jika proyek mengangkat kisah sejarah, kita mengubah **pendekatan penceritaan dan komposisi visual** agar patuh sejak awal di level naskah, sheet karakter, dan prompt.

---

## 1. Mengapa Prompt Sejarah Sering Ditolak Google Flow

Classifier keamanan Google Flow (Imagen 4 & Veo 3.1) memblokir generasi secara otomatis bila mendeteksi:
1. **Nama tokoh sejarah, politikus, pendiri bangsa, raja/sultan modern/klasik, tokoh agama, atau selebritas nyata** — termasuk di kolom **`Avoid:`**! Menulis `Avoid: Soekarno, Hatta` tetap memicu filter karena nama tokoh berpengaruh terbaca di teks prompt.
2. **Frasa permintaan kemiripan wajah (*likeness cues*):** `looks like`, `resembling`, `in the likeness of`, `biopic of`, `actual face of`, `founding father`, `proklamator`, `first president of`, `pahlawan nasional`.
3. **Kombinasi ikonografi pemimpin nyata (*iconic leader proxy*):** misalnya seragam safari putih + peci + teks proklamasi, atau tandu bambu + panglima gerilya.
4. **Gelar kekuasaan tanpa jangkar fiktif:** menulis `King`, `President`, `Sultan`, `General`, `Pangeran`, `Jenderal` pada *Character Sheet* fotorealistik tanpa menegaskan bahwa ia adalah tokoh fiktif orisinal.
5. **Pemicu sensitivitas sejarah:** kekerasan perang grafis (`gore`, `corpse`, `decapitated`, `massacre`), simbol kebencian (`swastika`, `nazi`), atau subjek anak di bawah umur dalam gaya fotorealistik.

---

## 2. Empat Pola Penceritaan Sejarah yang 100% Aman di Google Flow

| Pola Aman | Cara Kerja di Microdrama | Contoh Implementasi (lihat `assets/contoh/kawat-1945/`) |
|---|---|---|
| **1. Saksi Fiksi Era Sejarah** | Fokus pada rakyat biasa atau petugas fiktif di sekitar peristiwa besar: operator telegraf, juru tulis, penjahit, kurir, penjaga arsip. Berikan 6 atribut fisik biasa dan tambahkan frasa jangkar: `Original fictional period character, ordinary non-famous face, not based on any real historical or public figure.` | `SUTRISNO` (operator telegraf 24 thn) & `MARWOTO` (kepala pos 51 thn) di ruang telegraf 1945 |
| **2. Framing Non-Likeness** | Bila adegan harus menyinggung keputusan besar era sejarah, tampilkan **tampak belakang (*back-view*)**, **siluet di balik kaca buram/tirai**, **bayangan di dinding**, atau **close-up tangan** yang menyentuh dokumen/alat zaman. | `SHOT 1`: ECU tangan di kunci Morse kuningan + stempel lilin; `SHOT 2`: Marwoto tampak belakang dari ambang pintu |
| **3. Set Plate & Artefak Arsip Kosong** | Bangun atmosfer era 100% lewat arsitektur zaman, mebel jati, ubin terakota, lampu bankir, mesin ketik, atau kawat segel lilin (`absolutely no people`, `no readable text, no logos`). | `kantor_telegraf_plate.png` (24mm kosong) + properti `AMPLOP SEGEL LILIN` |
| **4. Arketipe Era Netral** | Gunakan deskripsi pakaian dan profesi spesifik zaman (`closed-collar period jacket`, `faded cotton lurik shirt`, `no official rank insignia or emblems`) alih-alih seragam ikonik tokoh tertentu. | Menghindari lencana kepangkatan resmi atau atribut ikonik pemimpin nyata |

---

## 3. Perbandingan Prompt Sebelum vs Sesudah (Before / After)

| Masalah | Prompt Rentan Ditolak Google Flow | Prompt Aman Microdrama (`kawat-1945`) |
|---|---|---|
| **Nama Tokoh di Sheet / `Avoid:`** | `THE PERSON: Indonesian leader resembling Soekarno in white safari and peci... Avoid: Hatta, Suharto` | `THE PERSON: Indonesian man, 24 years old, 169 cm, warm brown skin, neat short black hair... Original fictional period character, ordinary non-famous face, not based on any real historical or public figure.` |
| **Deskripsi Adegan Proklamasi / Rapat Sejarah** | `SHOT 1: Close-up of the founding father and proklamator reading the independence text.` | `SHOT 1: 50mm EXTREME CLOSE-UP of fictional clerk's hands pressing a brass stamp into warm red wax on an unmarked cream cotton envelope.` |
| **Latar Belakang Sejarah Perang** | `Battlefield strewn with corpses and blood splatter, soldiers marching under Nazi flags.` | `Pre-dawn telegraph room, distant shuttered wood slats, one cracked pendulum clock stopped at four-fifteen, quiet room tone.` |

---

## 4. Workflow Google Flow (`--target flow`) & Pembatasan Klip 4–8 Detik

Google Flow (*Imagen 4 / Nano Banana* + *Veo 3.1*) memiliki dua batas teknis sekaligus:
1. **Batas Kebijakan Tokoh Berpengaruh** pada tahap generate gambar (*Ingredients* / Sheet) maupun tahap video (*Veo 3.1*).
2. **Batas Durasi Klip 4–8 Detik per Generate** pada Veo 3.1 (*Ingredients-to-Video* → *Scene Extend* / *First-Last Frame*).

Cara memakai Microdrama untuk Google Flow:
```bash
# 1. Aktifkan konfigurasi proyek untuk Google Flow & mode sejarah (opsional, otomatis terdeteksi dari brief.md)
# .microdramarc.json: { "target_model": "flow", "historical_mode": true, "google_flow_policy": true }

# 2. Jalankan audit 32-poin lengkap (termasuk Cek #31 & #32)
python assets/tools/check_prompts.py <folder_proyek> --strict

# 3. Jalankan audit khusus kebijakan Google Flow
python assets/tools/microdrama_cli.py policy-check <folder_proyek> --target flow --strict

# 4. Ekspor paket Google Flow berisi flow_clip_plan (rencana Scene Extend per 4-8 detik) & policy_audit
python assets/tools/microdrama_cli.py export <folder_proyek> --target flow
```

---

## 5. Kustomisasi `.microdramarc.json`

Jika proyek Anda menyebut tokoh lokal spesifik atau memiliki nama fiktif yang kebetulan mirip kata umum, atur di `.microdramarc.json`:

```json
{
  "target_model": "flow",
  "historical_mode": "auto",
  "google_flow_policy": true,
  "blocked_figures": ["Nama Tokoh Lokal Tambahan"],
  "allowed_names": []
}
```

- `historical_mode`: `"auto"` (mendeteksi sinyal sejarah dari `brief.md`/`konsep.md`), `true`, atau `false`.
- `blocked_figures`: daftar tambahan nama tokoh yang wajib diblokir khusus untuk proyek ini.
- `allowed_names`: daftar pengecualian eksplisit jika nama fiktif biasa terdeteksi secara tidak sengaja.
