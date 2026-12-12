#!/usr/bin/env python3
"""Verifikator 32-poin proyek Microdrama v4.1 sebelum diserahkan ke user (Gerbang 7).

Pakai:
  python assets/tools/check_prompts.py <folder_proyek> [--json] [--strict]
Contoh:
  python assets/tools/check_prompts.py assets/contoh/alamat-yang-sama --strict

Cek otomatis mencakup (32 poin):
 1-2. Salinan identik blok cast.md (panjang + pendek) & set.md (lokasi + properti)
 3-4. Kelengkapan & urutan 11 blok prompt video + posisi CONTINUITY
   5. Triad Lokasi Ganda (Peta Referensi + Tag Lokasi per SHOT + CONTINUITY)
 6-8. Batas durasi 4-30 detik (atau override .microdramarc.json), konsistensi 3 titik, & total vs brief.md
   9. Kontinuitas timecode SHOT bersambung tanpa celah/tumpang tindih
  10. Bijeksi token [gambar_x] <-> berkas sheet/plate & baris Lampirkan/Simpan sebagai
11-12. Kata terlarang di dalam blok & larangan subtitle/caption di luar LANGUAGE
  13. Frasa pengaman wajib (kamera, subtitle, exactly as written/NO dialogue, NOT a montage, no freeze frame)
14-15. Invarian sheet karakter 3 panel & plate set/properti (no people)
  16. Detektor tabrakan posisi kamera berurutan (naskah.md & SHOT BREAKDOWN)
  17. Paritas pembagian scene naskah.md <-> prompt-video.md
  18. Detektor angka mentah di dalam kutipan dialog lisan
  19. Audit kecepatan bicara (default maks 3.2 kata/detik) & panjang kalimat vertikal
  20. Pemindai klise anti-sinetron & kata kosong across konsep, naskah, prompt
  21. Detektor tanda wajah ilegal (tanpa penanda 'Tanda wajah karena cerita:')
  22. Detektor kontaminasi kata orang di shot intip celah/kaca
  23. Detektor kontras ketiadaan benda & over-repetisi penegasan state
  24. Validasi anti-sinkronisasi figuran pada MOVEMENT NOTE saat >2 orang
  25. Validasi rubrik konsep.md & pencegahan duplikasi generate aset lintas episode
  26. Audit anggaran panjang karakter prompt terhadap profil model target (.microdramarc.json)
  27. Detektor aset yatim (orphan assets) yang dibuat di prompt-aset.md tapi tak pernah dipakai di prompt-video.md
  28. Heuristik sumbu 180 derajat / screen direction pada shot dialog berurutan
  29. Validasi rantai keyframe [frame_<slug>] & format berkas lampiran keyframe
  30. Konsistensi profil VOICE: lintas tokoh di cast.md (saat workflow hybrid voice aktif)
  31. Google Flow Prominent-People Policy: blokir nama tokoh berpengaruh/sejarah nyata & frasa likeness (termasuk di Avoid:)
  32. Keselamatan konten sejarah & operasional Google Flow (gelar tanpa jangkar fiktif, kekerasan grafis, minor, klip >8s)
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from dataclasses import dataclass, field
from typing import Any

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from microdrama_pkg.parser import (  # noqa: E402
    DIALOG_LINE_RE,
    DURASI_MAKS,
    DURASI_MIN,
    FRAME_TOKEN,
    MAX_SENTENCE_WORDS,
    MAX_WPS,
    MODEL_PROMPT_CHAR_BUDGETS,
    TOKEN,
    WORD_RE,
    baca_cast,
    baca_set,
    blok_kode,
    iter_episode_dirs,
    load_project_config,
    norm_cam,
    parse_brief,
    rata,
)
from microdrama_pkg.policy_guard import (  # noqa: E402
    audit_text_for_flow_policy,
    is_historical_project,
)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


BLOK = [
    "VIDEO STYLE & FORMAT",
    "LANGUAGE",
    "OPTICS",
    "CAMERA",
    "LIGHTING",
    "CRITICAL",
    "CHARACTERS",
    "LOCATION",
    "AUDIO",
    "MOVEMENT NOTE",
    "SHOT BREAKDOWN",
]
OPSIONAL = {"CONTINUITY": "LOCATION"}
TERLARANG = [
    "9:16",
    "16:9",
    "4:5",
    "21:9",
    "vertical",
    "horizontal",
    "===",
    ".png",
    ".jpg",
    "SCREENPLAY",
    "resolution",
    "seed",
    "fps",
    "8k",
    "4k",
    "masterpiece",
    "award winning",
    "ultra realistic",
    "hyper detailed",
]
KLISE_ID = [
    "kamu nggak akan pernah ngerti",
    "kau tidak akan pernah mengerti",
    "kamu siapa sih sebenarnya",
    "siapa kamu sebenarnya",
    "jangan pernah kembali ke sini",
    "aku sudah muak sama kamu",
    "saya sudah muak",
    "lihat saja nanti",
    "tunggu pembalasanku",
    "kamu akan menyesal",
    "asal kamu tahu ya",
    "hahaha!",
    "suasana mencekam",
    "hening mencekam",
    "air mata mengalir di pipinya",
    "tatapan tajam penuh kebencian",
    "senyum tipis penuh arti",
    "dunia seakan berhenti",
    "waktu terasa melambat",
]
KLISE_EN = [
    "cinematic masterpiece",
    "breathtaking",
    "stunning",
    "award winning photography",
]
FACIAL_MARKS_RE = re.compile(
    r"(?<!no )(?<!without )(?<!tanpa )\b(mole|scar|tattoo|piercing|birthmark|freckles|tahi lalat|bekas luka|codet|tato)\b",
    re.I,
)
PEEPHOLE_TRIGGER_RE = re.compile(
    r"(seen through the gap|looking through the gap|from the gap|through the keyhole|floor level right at the gap|through the crack|through frosted glass)",
    re.I,
)
PEEPHOLE_FORBIDDEN_RE = re.compile(
    r"\b(no face|no head|nobody|person|people|man|woman|eyes|eye|breath|breathing|POV)\b",
    re.I,
)
SCREEN_DIR_RE = re.compile(r"\b(looking|facing|glancing)\s+(?:to\s+)?(camera-left|camera-right|frame-left|frame-right|screen-left|screen-right)\b", re.I)
WORD_NUMBERS_MAP = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "dozen": 12,
    "fifteen": 15,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "hundred": 100,
}


@dataclass
class AuditResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    counts: dict[str, int] = field(
        default_factory=lambda: {
            "cast": 0,
            "sets": 0,
            "naskah": 0,
            "prompt aset": 0,
            "prompt video": 0,
        }
    )

    def err(self, tempat: str, pesan: str) -> None:
        self.errors.append(f"{tempat}: {pesan}")

    def warn(self, tempat: str, pesan: str) -> None:
        self.warnings.append(f"{tempat}: {pesan}")


def cek_nama_berkas(res: AuditResult, tempat: str, token: str, berkas: str | None) -> None:
    if berkas and not berkas.startswith(token[len("gambar_") :] + "_"):
        res.err(tempat, f"nama berkas {berkas} tidak sejalan dengan token [{token}]")


def pecah_blok(res: AuditResult, tempat: str, blk: str) -> dict[str, str]:
    posisi: dict[str, int] = {}
    for b in BLOK + list(OPSIONAL):
        m = re.search(r"^" + re.escape(b) + r"\b", blk, re.M)
        if m:
            posisi[b] = m.start()
        elif b in BLOK:
            res.err(tempat, f"blok {b} tidak ada")
    ada = [posisi[b] for b in BLOK if b in posisi]
    if ada != sorted(ada):
        res.err(tempat, "urutan sebelas blok salah")
    for b, sebelum in OPSIONAL.items():
        if b in posisi:
            sesudah = BLOK[BLOK.index(sebelum) + 1]
            if not posisi.get(sebelum, -1) < posisi[b] < posisi.get(sesudah, -1):
                res.err(tempat, f"blok {b} harus di antara {sebelum} dan {sesudah}")
    awal = sorted(posisi.values())
    isi: dict[str, str] = {}
    for b, p in posisi.items():
        berikut = [q for q in awal if q > p]
        isi[b] = blk[p : min(berikut) if berikut else len(blk)]
    return isi


def cek_klise(res: AuditResult, tempat: str, teks: str, is_prompt: bool = False) -> None:
    low = teks.lower()
    for frasa in KLISE_ID:
        if frasa in low:
            res.err(tempat, f"klise sinetron terdeteksi: '{frasa}'")
    if is_prompt:
        for frasa in KLISE_EN:
            if frasa in low:
                res.err(tempat, f"kata kosong AI terlarang di prompt: '{frasa}'")
        if "dramatic lighting" in low:
            res.err(tempat, "'dramatic lighting' tanpa sumber cahaya konkret terdeteksi")


def cek_konsep(res: AuditResult, folder: pathlib.Path) -> None:
    konsep_file = folder / "konsep.md"
    if not konsep_file.exists():
        res.err("konsep.md", "berkas konsep.md tidak ditemukan")
        return
    teks = konsep_file.read_text(encoding="utf-8")
    cek_klise(res, "konsep.md", teks, is_prompt=False)

    premis_m = re.search(r"## Premis\s*\n(.*?)(?=\n## |\Z)", teks, re.S)
    if premis_m:
        items = re.findall(r"^\s*[1-3]\.\s+\*\*[^*]+\*\*", premis_m.group(1), re.M)
        if len(items) < 3:
            res.err("konsep.md", f"Premis harus 3 baris (Cerita, Detail meleset, Aturan tokoh), ditemukan {len(items)}")

    dipilih = re.search(r"Dipilih user:\s*(.+)", teks)
    if not dipilih or "<diisi" in dipilih.group(1):
        res.err("konsep.md", "hook belum dipilih di baris 'Dipilih user:'")

    rubrik_m = re.search(r"## Skor rubrik\s*\n(.*?)(?=\n## |\Z)", teks, re.S)
    if not rubrik_m:
        res.warn("konsep.md", "bagian '## Skor rubrik' tidak ditemukan")
        return
    r_text = rubrik_m.group(1)
    scores = [
        int(x)
        for x in re.findall(
            r"(?:Hook|Spesifik|Detail meleset|Dialog|Diam|Tanam & bayar|Akhir)\s+(\d+)",
            r_text,
            re.I,
        )
    ]
    if not scores:
        res.err("konsep.md", "skor rubrik belum diisi angka (masih placeholder atau kosong)")
    else:
        low_scores = [s for s in scores if s < 4]
        if low_scores:
            res.err("konsep.md", f"skor rubrik ada yang di bawah 4 ({scores})")
        avg = sum(scores) / len(scores)
        if avg < 4.3:
            res.err("konsep.md", f"rata-rata skor rubrik {avg:.2f} di bawah 4.3")
    if re.search(r"Konsisten\s+Tidak\b", r_text, re.I):
        res.err("konsep.md", "gerbang rubrik 'Konsisten' bernilai Tidak")
    if re.search(r"Tanpa teks\s+Tidak\b", r_text, re.I):
        res.err("konsep.md", "gerbang rubrik 'Tanpa teks' bernilai Tidak")


def cek_durasi(
    res: AuditResult,
    tempat: str,
    blk: str,
    dur_judul: int | None,
    cfg: dict[str, Any] | None = None,
) -> tuple[int, list[tuple[int, int, int, str]]]:
    cfg = cfg or {}
    dur_min = int(cfg.get("durasi_min", DURASI_MIN))
    dur_maks = int(cfg.get("durasi_maks", DURASI_MAKS))

    m = re.search(r"^(\d+)-second scene", blk, re.M)
    dur = int(m.group(1)) if m else None
    if dur is None:
        res.err(tempat, "durasi tidak disebut di awal VIDEO STYLE & FORMAT")
        return 0, []
    if not dur_min <= dur <= dur_maks:
        res.err(tempat, f"durasi {dur} s di luar {dur_min}-{dur_maks} detik per generate")
    if dur_judul is not None and dur_judul != dur:
        res.err(tempat, f"judul bilang {dur_judul} detik, prompt bilang {dur} detik")
    m = re.search(r"^SCENE \[00:00-00:(\d\d)\]", blk, re.M)
    if not m:
        res.err(tempat, "baris SCENE [00:00-00:NN] tidak ada")
    elif int(m.group(1)) != dur:
        res.err(tempat, f"timecode SCENE berakhir di {m.group(1)} s, durasi {dur} s")
    if re.search(r"^SCENE \d", blk, re.M):
        res.err(tempat, "SCENE bernomor di dalam prompt — tiap prompt satu generate, tanpa nomor")

    shot_matches = list(re.finditer(r"^SHOT (\d+) \((\d+)-(\d+)s\)", blk, re.M))
    if not shot_matches:
        res.err(tempat, "tidak ada baris SHOT")
        return dur, []

    shots_parsed: list[tuple[int, int, int, str]] = []
    harap = 0
    for idx, sm in enumerate(shot_matches):
        n, a, b = int(sm.group(1)), int(sm.group(2)), int(sm.group(3))
        if n != idx + 1:
            res.err(tempat, f"SHOT {n} seharusnya bernomor {idx + 1}")
        if a != harap:
            res.err(tempat, f"SHOT {n} mulai di {a} s, seharusnya {harap} s")
        if b <= a:
            res.err(tempat, f"SHOT {n} berdurasi nol atau mundur")
        harap = b
        end_pos = shot_matches[idx + 1].start() if idx + 1 < len(shot_matches) else len(blk)
        shots_parsed.append((n, a, b, blk[sm.start() : end_pos]))
    if harap != dur:
        res.err(tempat, f"SHOT terakhir berakhir di {harap} s, durasi scene {dur} s")
    return dur, shots_parsed


def extract_shot_camera_pos(shot_text: str) -> str | None:
    first_para = shot_text.split(":", 1)[0]
    first_para = re.sub(r"^SHOT \d+ \(\d+-\d+s\)(?: — [^—]+ —)?", "", first_para)
    m = re.search(r"\bfrom\s+([^,;\n]+)", first_para, re.I)
    if not m:
        return None
    return norm_cam(m.group(1))


def cek_shot_semantics(
    res: AuditResult,
    tempat: str,
    shots: list[tuple[int, int, int, str]],
    char_names: list[str],
    cfg: dict[str, Any] | None = None,
) -> None:
    cfg = cfg or {}
    max_wps = float(cfg.get("max_wps", MAX_WPS))
    max_sent_words = int(cfg.get("max_sentence_words", MAX_SENTENCE_WORDS))

    prev_pos: str | None = None
    prev_n: int | None = None
    prev_speaker_dir: tuple[str, str] | None = None

    for n, a, b, s_text in shots:
        shot_dur = max(1, b - a)
        header_line = s_text.split(":", 1)[0]

        # 16. Consecutive camera position inside prompt
        cam_pos = extract_shot_camera_pos(s_text)
        if cam_pos and prev_pos and cam_pos == prev_pos:
            res.err(tempat, f"SHOT {prev_n} dan SHOT {n} memakai posisi kamera sama ('{cam_pos}')")
        prev_pos, prev_n = cam_pos, n

        # 18 & 19. Spoken dialogue digits and acoustic pacing (config-driven)
        spoken_pairs = DIALOG_LINE_RE.findall(s_text)
        total_words = 0
        for _spk, line in spoken_pairs:
            if re.search(r"\d", line):
                res.err(tempat, f"SHOT {n} dialog mengandung angka mentah ('{line}') — tulis sebagai kata")
            words = WORD_RE.findall(line)
            total_words += len(words)
            for sent in re.split(r"[.!?]+", line):
                s_words = WORD_RE.findall(sent)
                if len(s_words) > max_sent_words:
                    res.warn(
                        tempat,
                        f"SHOT {n} kalimat dialog {len(s_words)} kata (>{max_sent_words} kata terasa pidato di vertikal)",
                    )
        if total_words > 0:
            wps = total_words / shot_dur
            if wps > max_wps:
                res.warn(
                    tempat,
                    f"SHOT {n} kecepatan bicara {wps:.1f} kata/detik ({total_words} kata/{shot_dur}s > {max_wps} wps)",
                )

        # 28. 180-degree / screen direction heuristic on consecutive same-speaker dialogue shots
        dir_m = SCREEN_DIR_RE.search(s_text)
        cur_side = "left" if (dir_m and "left" in dir_m.group(2).lower()) else ("right" if dir_m else None)
        if spoken_pairs and cur_side:
            cur_spk = spoken_pairs[0][0].strip().upper()
            if prev_speaker_dir and prev_speaker_dir[0] == cur_spk and prev_speaker_dir[1] != cur_side:
                res.warn(
                    tempat,
                    f"SHOT {n} arah pandang {cur_spk} berbalik ({prev_speaker_dir[1]} -> {cur_side}) — periksa aturan sumbu 180 derajat",
                )
            prev_speaker_dir = (cur_spk, cur_side)
        else:
            prev_speaker_dir = None

        # 22. Peephole / gap contamination check
        if PEEPHOLE_TRIGGER_RE.search(header_line):
            body = re.sub(r"The shot ends .*$", "", s_text, flags=re.M)
            hit = PEEPHOLE_FORBIDDEN_RE.search(body)
            if hit:
                res.err(tempat, f"SHOT {n} (shot lewat celah/kaca) menyebut kata orang terlarang: '{hit.group(0)}'")
            for cname in char_names:
                if cname and re.search(r"\b" + re.escape(cname) + r"\b", body):
                    res.err(tempat, f"SHOT {n} (shot lewat celah/kaca) menyebut nama tokoh '{cname}'")

        # 23a. Absence contrast check
        if re.search(r"(missing|nothing on it|not an object|clean rectangle)", s_text, re.I):
            c_hit = re.search(r"\b(darker|deeper colour|deeper color)\b", s_text, re.I)
            if c_hit:
                res.err(tempat, f"SHOT {n} ketiadaan benda memakai kata kontras '{c_hit.group(0)}'")


def cek_crowd_and_continuity(res: AuditResult, tempat: str, isi: dict[str, str], blk: str) -> None:
    crit = rata(isi.get("CRITICAL", ""))
    mov = rata(isi.get("MOVEMENT NOTE", ""))

    has_crowd = False
    if re.search(r"\b(background|staff|employees|guests|crowd|villagers|bystanders)\b", crit, re.I):
        if not re.search(r"background\s*—\s*none", rata(isi.get("CHARACTERS", "")), re.I):
            for num_word, val in WORD_NUMBERS_MAP.items():
                if val > 2 and re.search(rf"\b{num_word}\b", crit, re.I):
                    has_crowd = True
            for d_str in re.findall(r"\b(\d+)\b", crit):
                if int(d_str) > 2:
                    has_crowd = True
            if re.search(r"\b(crowd|several|group of)\b", crit, re.I):
                has_crowd = True

    if has_crowd:
        if not re.search(r"(NEVER react as a block|never a synchronised|never a synchronized)", mov, re.I):
            res.err(tempat, "CRITICAL menyebut >2 figuran/orang, tapi MOVEMENT NOTE tidak melarang gerakan serempak")

    for pat in (r"(?<!mouth )stays closed", r"never opens", r"(?<!mouth )stays shut", r"remains closed"):
        occurrences = len(re.findall(pat, blk, re.I))
        if occurrences > 2:
            res.warn(tempat, f"frasa pengunci objek '{pat}' diulang {occurrences}x (>2x berisiko diubah model)")


def cek_flow_policy_text(
    res: AuditResult,
    tempat: str,
    teks: str,
    *,
    context: str,
    historical_mode: bool,
    cfg: dict[str, Any] | None = None,
) -> None:
    """Checks #31 & #32: Google Flow Prominent-People & Historical Content Policy enforcement."""
    cfg = cfg or {}
    if not bool(cfg.get("google_flow_policy", True)):
        return
    target_model = str(cfg.get("target_model", "generic")).lower()
    flow_target = target_model in {"flow", "veo31"}
    custom_blocked = list(cfg.get("blocked_figures") or [])
    custom_allowed = list(cfg.get("allowed_names") or [])

    audit = audit_text_for_flow_policy(
        teks,
        context=context,
        historical_mode=historical_mode,
        flow_target=flow_target,
        custom_blocked=custom_blocked,
        custom_allowed=custom_allowed,
    )
    for v in audit["violations"]:
        res.err(tempat, f"{v['reason']} Perbaikan: {v['fix']}")
    for w in audit["warnings"]:
        res.warn(tempat, f"{w['reason']} Saran: {w['fix']}")


def cek_prompt_video(
    res: AuditResult,
    f: pathlib.Path,
    cast: dict[str, dict[str, Any]],
    sets: dict[str, dict[str, Any]],
    cfg: dict[str, Any] | None = None,
    used_tokens: set[str] | None = None,
    historical_mode: bool = False,
) -> tuple[int, list[tuple[int, int]]]:
    cfg = cfg or {}
    shot_mode = str(cfg.get("shot_mode", "multi")).lower()
    target_model = str(cfg.get("target_model", "generic")).lower()
    char_budget = cfg.get("max_prompt_chars")
    if char_budget is None:
        char_budget = MODEL_PROMPT_CHAR_BUDGETS.get(target_model)

    total = 0
    scene_durs: list[tuple[int, int]] = []
    peta = {t: c["berkas"] for t, c in cast.items()}
    peta.update({s["token"]: s["berkas"] for s in sets.values() if s["token"]})
    char_names = [c["nama"] for c in cast.values()]

    scene_idx = 0
    for sek in re.split(r"\n## ", f.read_text(encoding="utf-8"))[1:]:
        kode = blok_kode(sek)
        if not kode:
            continue
        scene_idx += 1
        judul = sek.splitlines()[0].strip()
        tempat = f"{f.parent.name}/{f.name} [{judul}]"
        blk = kode[0]
        blk_rata = rata(blk)
        res.counts["prompt video"] += 1

        isi = pecah_blok(res, tempat, blk)

        # 26. Prompt character budget vs target model
        if char_budget and len(blk.strip()) > int(char_budget):
            res.warn(
                tempat,
                f"panjang prompt {len(blk.strip())} karakter melampaui anggaran model '{target_model}' ({char_budget} karakter)",
            )

        # 31-32. Google Flow Prominent-People & Historical Policy check
        cek_flow_policy_text(
            res,
            tempat,
            blk,
            context="video",
            historical_mode=historical_mode,
            cfg=cfg,
        )

        for kata in TERLARANG:
            if re.search(
                r"(?<!\w)" + re.escape(kata.lower()) + r"(?!\w)" if kata.isalnum() else re.escape(kata.lower()),
                blk_rata.lower(),
            ):
                res.err(tempat, f"kata terlarang di dalam prompt: {kata!r}")

        cek_klise(res, tempat, blk, is_prompt=True)

        luar_language = blk_rata.lower().replace(rata(isi.get("LANGUAGE", "")).lower(), "")
        for kata in ("subtitle", "caption"):
            if kata in luar_language:
                res.err(tempat, f"'{kata}' muncul di luar blok LANGUAGE")

        m = re.search(r"(\d+) detik", judul)
        dur, shots = cek_durasi(res, tempat, blk, int(m.group(1)) if m else None, cfg=cfg)
        if target_model == "flow" and dur > 8 and bool(cfg.get("google_flow_policy", True)):
            res.warn(
                tempat,
                f"durasi {dur} s melebihi batas 8 detik per klip Google Flow Veo 3.1 — pecah menjadi klip 4-8s atau gunakan 'export --target flow' untuk rencana Scene Extend",
            )
        total += dur
        scene_durs.append((scene_idx, dur))

        cek_shot_semantics(res, tempat, shots, char_names, cfg=cfg)
        cek_crowd_and_continuity(res, tempat, isi, blk)

        baris = next((l for l in sek.splitlines() if l.startswith("Lampirkan:")), "")
        lampiran = set(re.findall(r"`([^`]+)`", baris))
        dipakai = set(re.findall(TOKEN, blk))
        if used_tokens is not None:
            used_tokens.update(dipakai)

        # 29. Keyframe continuity chain validation ([frame_<slug>])
        frame_tokens = set(re.findall(FRAME_TOKEN, blk))
        frame_files_expected: set[str] = set()
        for ft in sorted(frame_tokens):
            slug = ft.removeprefix("frame_")
            matched_frame = next(
                (fn for fn in lampiran if fn in {f"{slug}_frame.png", f"{slug}_keyframe.png", f"{ft}.png"}),
                None,
            )
            if not matched_frame:
                res.err(tempat, f"token keyframe [{ft}] dipakai tapi {slug}_frame.png tidak ada di baris Lampirkan")
            else:
                frame_files_expected.add(matched_frame)
            if f"gambar_{slug}" in dipakai:
                res.warn(
                    tempat,
                    f"token keyframe [{ft}] dan [gambar_{slug}] berbagi slug sama — gunakan slug unik (mis. frame_ep01_s02_end)",
                )

        for t in sorted(dipakai):
            if t not in peta:
                res.err(tempat, f"token [{t}] tidak terdaftar di cast.md / set.md")
            elif peta[t] not in lampiran:
                res.err(tempat, f"token [{t}] dipakai tapi {peta[t]} tidak ada di baris Lampirkan")
        expected_files = {peta.get(t) for t in dipakai} | frame_files_expected
        for b in sorted(lampiran - expected_files):
            res.err(tempat, f"{b} dilampirkan tapi tokennya tidak dipakai di prompt")

        char = rata(isi.get("CHARACTERS", ""))
        for t, c in cast.items():
            if t in dipakai and rata(c["pendek"].split("<")[0]) not in char:
                res.err(tempat, f"bentuk pendek {c['nama']} tidak identik dengan cast.md")
        lok = rata(isi.get("LOCATION", ""))
        for nama, s in sets.items():
            b = rata(s["blok"])
            if s["token"]:
                if s["token"] in dipakai and b not in lok:
                    res.err(tempat, f"blok {nama} tidak identik dengan set.md")
            elif b[:40] in blk_rata and b not in lok:
                res.err(tempat, f"properti {nama} dipakai tapi tidak tersalin identik di LOCATION")

        lokasi = [s for s in sets.values() if s["token"] in dipakai and not s["properti"]]
        if len(lokasi) > 1:
            ganda = f"{len(lokasi)} plate lokasi dalam satu generate"
            for n in re.findall(r"^SHOT (\d+) \(\d+-\d+s\)(?! — [^—]{1,100} —)", blk, re.M):
                res.err(tempat, f"SHOT {n} tanpa tag lokasi ({ganda})")
            if "SHOT" not in lok:
                res.err(tempat, f"LOCATION tidak memetakan plate ke shot ({ganda})")
            if "CONTINUITY" not in isi:
                res.err(tempat, f"blok CONTINUITY tidak ada untuk mengunci posisi tokoh ({ganda})")

        if shot_mode != "single" or len(shots) > 1:
            if "Never two consecutive shots from the same position" not in rata(isi.get("CAMERA", "")):
                res.err(tempat, "CAMERA tidak memuat 'Never two consecutive shots from the same position'")
        lang = rata(isi.get("LANGUAGE", ""))
        if "No subtitles" not in lang:
            res.err(tempat, "LANGUAGE tidak melarang subtitle")
        if "exactly as written" not in lang and "NO spoken dialogue" not in lang:
            res.err(tempat, "LANGUAGE tidak memuat 'exactly as written' atau 'NO spoken dialogue'")
        if "NOT a montage" not in blk_rata:
            res.err(tempat, "VIDEO STYLE & FORMAT tidak memuat 'NOT a montage'")
        if "no freeze frame" not in blk_rata:
            res.err(tempat, "penutup tidak memuat 'no freeze frame'")

    return total, scene_durs


def cek_prompt_aset(
    res: AuditResult,
    f: pathlib.Path,
    cast: dict[str, dict[str, Any]],
    sets: dict[str, dict[str, Any]],
    seen_assets: dict[str, str],
    cfg: dict[str, Any] | None = None,
    historical_mode: bool = False,
) -> None:
    teks_penuh = f.read_text(encoding="utf-8")
    ep_name = f.parent.name
    for sek in re.split(r"\n## ", teks_penuh)[1:]:
        kode = blok_kode(sek)
        if not kode:
            continue
        tempat = f"{ep_name}/{f.name} [{sek.splitlines()[0].strip()}]"
        blk = rata(kode[0])
        res.counts["prompt aset"] += 1
        simpan = re.search(r"Simpan sebagai: `([^`]+)` → token `" + TOKEN + "`", sek)
        if not simpan:
            res.err(tempat, "baris 'Simpan sebagai: `berkas` → token `[gambar_x]`' tidak ada")
            continue
        berkas, token = simpan.groups()
        cek_nama_berkas(res, tempat, token, berkas)

        if token in seen_assets:
            res.err(
                tempat,
                f"aset [{token}] ({berkas}) sudah dibuat di {seen_assets[token]} — seharusnya masuk baris 'Pakai ulang'",
            )
        else:
            seen_assets[token] = ep_name

        if token in cast:
            c = cast[token]
            if c["berkas"] != berkas:
                res.err(tempat, f"berkas {berkas} beda dengan cast.md ({c['berkas']})")
            orang, _, baju = c["panjang"].partition("WARDROBE:")
            if rata(orang) not in blk:
                res.err(tempat, f"bentuk panjang {c['nama']} tidak identik dengan cast.md")
            if rata("WARDROBE:" + baju) not in blk:
                res.err(tempat, f"WARDROBE {c['nama']} tidak identik dengan cast.md")
            if f"label reading {c['nama']}" not in blk:
                res.err(tempat, f"label nama {c['nama']} tidak ada")
            for wajib in ("missing head", "different faces between panels"):
                if wajib not in blk:
                    res.err(tempat, f"Avoid tidak memuat '{wajib}'")
            urut = [blk.find(p) for p in ("LEFT PANEL: tight close-up", "MIDDLE PANEL", "RIGHT PANEL")]
            if -1 in urut or urut != sorted(urut):
                res.err(tempat, "panel harus berurutan: close-up kiri, depan tengah, belakang kanan")
            cek_flow_policy_text(
                res,
                tempat,
                kode[0],
                context="asset_sheet",
                historical_mode=historical_mode,
                cfg=cfg,
            )
        else:
            s = next((s for s in sets.values() if s["token"] == token), None)
            if not s:
                res.err(tempat, f"token [{token}] tidak terdaftar di cast.md / set.md")
                continue
            if s["berkas"] != berkas:
                res.err(tempat, f"berkas {berkas} beda dengan set.md ({s['berkas']})")
            if rata(s["blok"]) not in blk:
                res.err(tempat, "blok tidak identik dengan set.md")
            if "absolutely no people" not in blk:
                res.err(tempat, "plate tidak memuat 'absolutely no people'")
            cek_flow_policy_text(
                res,
                tempat,
                kode[0],
                context="asset_plate",
                historical_mode=historical_mode,
                cfg=cfg,
            )


def cek_naskah(
    res: AuditResult,
    f: pathlib.Path,
    durasi_ep: int | None,
    cfg: dict[str, Any] | None = None,
) -> list[tuple[int, int]]:
    cfg = cfg or {}
    dur_min = int(cfg.get("durasi_min", DURASI_MIN))
    dur_maks = int(cfg.get("durasi_maks", DURASI_MAKS))

    teks = f.read_text(encoding="utf-8")
    tempat = f"{f.parent.name}/{f.name}"
    res.counts["naskah"] += 1
    cek_klise(res, tempat, teks, is_prompt=False)

    shot_rows = re.findall(
        r"^\|\s*(s\d+)\s*\|\s*(\d+)\s*s\s*\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|",
        teks,
        re.M,
    )
    total = sum(int(row[1]) for row in shot_rows)
    if durasi_ep and total != durasi_ep:
        res.err(tempat, f"shot list berjumlah {total} s, brief {durasi_ep} s")

    prev_shot: str | None = None
    prev_cam: str | None = None
    prev_set: str | None = None
    for s_id, _dur, set_cell, _who, _size, cam_pos, _dlg in shot_rows:
        nc = norm_cam(cam_pos)
        ns = rata(set_cell).lower()
        if nc and prev_cam and nc == prev_cam and ns == prev_set:
            res.err(tempat, f"{prev_shot} dan {s_id} memakai posisi kamera sama ('{cam_pos.strip()}')")
        prev_shot, prev_cam, prev_set = s_id, nc, ns

    scene_rows = re.findall(r"^\|\s*(\d+)\s*\|\s*s\d+[^|]*\|\s*(\d+)\s*s\s*\|", teks, re.M)
    scenes_parsed: list[tuple[int, int]] = []
    for s_num, d_str in scene_rows:
        d = int(d_str)
        scenes_parsed.append((int(s_num), d))
        if not dur_min <= d <= dur_maks:
            res.err(tempat, f"scene {s_num} ({d} s) di luar {dur_min}-{dur_maks} detik per generate")
    return scenes_parsed


def cek_cast_rules(
    res: AuditResult,
    cast: dict[str, dict[str, Any]],
    cfg: dict[str, Any] | None = None,
    historical_mode: bool = False,
) -> None:
    voices_defined = [c["nama"] for c in cast.values() if c.get("voice")]
    voices_missing = [c["nama"] for c in cast.values() if not c.get("voice")]
    for c in cast.values():
        m = FACIAL_MARKS_RE.search(c["panjang"])
        if m and not c["story_mark"]:
            res.err(
                "cast.md",
                f"{c['nama']} memuat tanda wajah '{m.group(0)}' tanpa pengecualian 'Tanda wajah karena cerita:'",
            )
        cek_flow_policy_text(
            res,
            f"cast.md [{c['nama']}]",
            f"{c['nama']}\n{c['panjang']}\n{c['pendek']}",
            context="cast",
            historical_mode=historical_mode,
            cfg=cfg,
        )
    # 30. Optional VOICE: bible consistency check (when at least one character uses VOICE)
    if voices_defined and voices_missing:
        res.warn(
            "cast.md",
            f"profil VOICE: aktif untuk {', '.join(voices_defined)}, tapi belum diisi untuk: {', '.join(voices_missing)}",
        )


def run_checks(folder: pathlib.Path, strict: bool = False) -> dict[str, Any]:
    res = AuditResult()
    brief_path = folder / "brief.md"
    if not brief_path.exists():
        res.err("brief.md", "berkas brief.md tidak ditemukan")
        return {
            "status": "error",
            "folder": str(folder),
            "summary": res.counts,
            "errors": res.errors,
            "warnings": res.warnings,
        }

    cfg = load_project_config(folder)
    brief_data = parse_brief(folder)
    konsep_p = folder / "konsep.md"
    konsep_text = konsep_p.read_text(encoding="utf-8") if konsep_p.exists() else ""
    historical_mode = is_historical_project(brief_data, cfg, konsep_text)

    m = re.search(r"\| Durasi \|\s*(\d+)\s*(?:detik|s\b)?", brief_path.read_text(encoding="utf-8"), re.I)
    durasi_ep = int(m.group(1)) if m else None
    cek_konsep(res, folder)
    cast, sets = baca_cast(folder), baca_set(folder)
    res.counts["cast"] = len(cast)
    res.counts["sets"] = len(sets)
    cek_cast_rules(res, cast, cfg=cfg, historical_mode=historical_mode)

    for t, c in cast.items():
        cek_nama_berkas(res, "cast.md", t, c["berkas"])
    for s in sets.values():
        if s["token"]:
            cek_nama_berkas(res, "set.md", s["token"], s["berkas"])

    seen_assets: dict[str, str] = {}
    used_tokens: set[str] = set()
    ep_dirs = iter_episode_dirs(folder)
    for ep in ep_dirs:
        naskah_scenes: list[tuple[int, int]] = []
        if (ep / "naskah.md").exists():
            naskah_scenes = cek_naskah(res, ep / "naskah.md", durasi_ep, cfg=cfg)
        if (ep / "prompt-aset.md").exists():
            cek_prompt_aset(res, ep / "prompt-aset.md", cast, sets, seen_assets, cfg=cfg, historical_mode=historical_mode)
        if (ep / "prompt-video.md").exists():
            total, pv_scenes = cek_prompt_video(
                res, ep / "prompt-video.md", cast, sets, cfg=cfg, used_tokens=used_tokens, historical_mode=historical_mode
            )
            if durasi_ep and total != durasi_ep:
                res.err(f"{ep.name}/prompt-video.md", f"total {total} s, brief {durasi_ep} s")
            if naskah_scenes and pv_scenes and naskah_scenes != pv_scenes:
                res.err(
                    f"{ep.name}",
                    f"pembagian scene naskah.md {naskah_scenes} tidak cocok dengan prompt-video.md {pv_scenes}",
                )
        else:
            res.err(ep.name, "prompt-video.md belum ada")

    # 27. Orphan asset detection (generated in prompt-aset.md, never used in any prompt-video.md)
    if res.counts["prompt video"] > 0:
        for tok, ep_created in sorted(seen_assets.items()):
            if tok not in used_tokens:
                res.warn(
                    f"{ep_created}/prompt-aset.md",
                    f"aset yatim [{tok}] dibuat tapi tidak pernah dipakai di prompt-video.md mana pun",
                )

    if strict and res.warnings:
        res.errors.extend([f"[STRICT] {w}" for w in res.warnings])
        res.warnings = []

    google_flow_safe = not any("Google Flow Policy" in e for e in res.errors)
    return {
        "status": "ok" if not res.errors else "error",
        "folder": str(folder),
        "config": cfg,
        "historical_mode": historical_mode,
        "google_flow_safe": google_flow_safe,
        "summary": res.counts,
        "errors": res.errors,
        "warnings": res.warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verifikator 32-poin proyek Microdrama v4.1 (Gerbang 7)."
    )
    parser.add_argument("folder", help="Path folder proyek Microdrama (mis. film/alamat-yang-sama)")
    parser.add_argument("--json", action="store_true", help="Keluarkan laporan dalam format JSON")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Promosikan peringatan lunak (kecepatan bicara, kalimat panjang, aset yatim) menjadi error",
    )
    args = parser.parse_args(argv)
    folder = pathlib.Path(args.folder)
    if not folder.exists() or not folder.is_dir():
        if args.json:
            print(json.dumps({"status": "error", "errors": [f"Folder tidak ditemukan: {folder}"]}, indent=2))
        else:
            print(f"Folder tidak ditemukan: {folder}")
        return 2

    report = run_checks(folder, strict=args.strict)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["status"] == "ok" else 1

    c = report["summary"]
    print(
        f"Dicek: {c['cast']} tokoh, {c['sets']} set & properti, {c['naskah']} naskah, "
        f"{c['prompt aset']} prompt aset, {c['prompt video']} prompt video."
    )
    if report["warnings"]:
        print(f"\n{len(report['warnings'])} peringatan:")
        for w in report["warnings"]:
            print(f"  ! {w}")
    if report["errors"]:
        print(f"\n{len(report['errors'])} masalah:")
        for e in report["errors"]:
            print(f"  - {e}")
        return 1
    print("Semua cek lolos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
