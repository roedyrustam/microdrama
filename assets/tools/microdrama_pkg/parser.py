"""Unified markdown & project parser for Microdrama v4.0 (zero external dependencies).

Single source of truth shared across check_prompts.py, microdrama_cli.py,
exporters.py, studio_html.py, and microdrama_mcp.py.
"""
from __future__ import annotations

import json
import pathlib
import re
from typing import Any

DURASI_MIN, DURASI_MAKS = 4, 30
MAX_WPS = 3.2
MAX_SENTENCE_WORDS = 14
TOKEN = r"\[(gambar_[a-z0-9_]+)\]"
FRAME_TOKEN = r"\[(frame_[a-z0-9_]+)\]"

# Unified spoken dialogue line matcher: supports straight/curly quotes and mixed-case speaker names
DIALOG_LINE_RE = re.compile(
    r'^[ \t]*([A-Za-z0-9_ .-]{1,36})(?:\s*\([^)]*\))?:\s*["“]([^"”]+)["”]',
    re.M,
)
WORD_RE = re.compile(r"[A-Za-zÀ-ÿ0-9]+(?:['-][A-Za-zÀ-ÿ0-9]+)*")

MODEL_PROMPT_CHAR_BUDGETS: dict[str, int | None] = {
    "generic": None,
    "flow": 4000,
    "kling": 2500,
    "seedance": 3500,
    "veo31": 4000,
    "sora2": 4000,
    "runway": 2000,
    "comfyui": 5000,
}


def rata(teks: str) -> str:
    return " ".join(teks.split())


def blok_kode(teks: str) -> list[str]:
    return re.findall(r"```[^\n]*\n(.*?)```", teks, re.S)


def norm_cam(pos: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", pos.lower())
    return rata(cleaned)


def iter_episode_dirs(folder: pathlib.Path) -> list[pathlib.Path]:
    """Return episode directories (ep01, ep02, ..., ep10) sorted numerically."""
    if not folder.is_dir():
        return []
    return sorted(
        (p for p in folder.iterdir() if p.is_dir() and re.fullmatch(r"ep\d+", p.name)),
        key=lambda p: int(p.name[2:]),
    )


def load_project_config(folder: pathlib.Path) -> dict[str, Any]:
    """Load optional .microdramarc.json overrides for a project."""
    cfg_path = folder / ".microdramarc.json"
    defaults: dict[str, Any] = {
        "max_wps": MAX_WPS,
        "max_sentence_words": MAX_SENTENCE_WORDS,
        "durasi_min": DURASI_MIN,
        "durasi_maks": DURASI_MAKS,
        "shot_mode": "multi",
        "target_model": "generic",
        "max_prompt_chars": None,
        "google_flow_policy": True,
        "historical_mode": "auto",
        "blocked_figures": [],
        "allowed_names": [],
    }
    if not cfg_path.exists():
        return defaults
    try:
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            defaults.update(raw)
    except Exception:
        pass
    return defaults


def _extract_voice_profile(section_text: str) -> str:
    """Extract optional VOICE profile from a cast.md character section."""
    # Match either inline `**VOICE** ... : ...` / `VOICE: ...` or a fenced block after VOICE header
    m_block = re.search(
        r"(?:\*\*VOICE[^*]*\*\*|VOICE)\s*(?:\([^)]*\))?\s*:?\s*\n```[^\n]*\n(.*?)```",
        section_text,
        re.S | re.I,
    )
    if m_block:
        return rata(m_block.group(1))
    m_line = re.search(
        r"^(?:\*\*)?VOICE:?(?:\*\*)?(?:\s*\([^)]*\))?:?\s+(.+)$",
        section_text,
        re.M | re.I,
    )
    if m_line:
        return m_line.group(1).strip()
    return ""


def baca_cast(folder: pathlib.Path) -> dict[str, dict[str, Any]]:
    cast_file = folder / "cast.md"
    if not cast_file.exists():
        return {}
    cast: dict[str, dict[str, Any]] = {}
    for sek in re.split(r"\n#{2,3} ", cast_file.read_text(encoding="utf-8"))[1:]:
        kode = blok_kode(sek)
        token = re.search(r"Token: `" + TOKEN + "`", sek)
        if len(kode) < 2 or not token:
            continue
        berkas = re.search(r"Berkas sheet: `([^`]+)`", sek)
        has_story_mark = bool(re.search(r"Tanda wajah karena cerita:", sek, re.I))
        voice = _extract_voice_profile(sek)
        cast[token.group(1)] = {
            "nama": sek.splitlines()[0].strip(),
            "berkas": berkas.group(1) if berkas else None,
            "panjang": kode[0],
            "pendek": kode[1],
            "story_mark": has_story_mark,
            "voice": voice,
        }
    return cast


def baca_set(folder: pathlib.Path) -> dict[str, dict[str, Any]]:
    set_file = folder / "set.md"
    if not set_file.exists():
        return {}
    sets: dict[str, dict[str, Any]] = {}
    bagian = re.split(r"\n(#{2,3}) ", set_file.read_text(encoding="utf-8"))
    for pagar, sek in zip(bagian[1::2], bagian[2::2]):
        kode = blok_kode(sek)
        if not kode:
            continue
        token = re.search(r"Token: `" + TOKEN + "`", sek)
        berkas = re.search(r"Berkas plate: `([^`]+)`", sek)
        sets[sek.splitlines()[0].strip()] = {
            "token": token.group(1) if token else None,
            "berkas": berkas.group(1) if berkas else None,
            "blok": kode[0],
            "properti": pagar == "###",
        }
    return sets


def collect_asset_maps(folder: pathlib.Path) -> tuple[dict[str, str], dict[str, str]]:
    """Build bidirectional filename <-> [gambar_x] token maps from cast.md and set.md."""
    cast = baca_cast(folder)
    sets = baca_set(folder)
    token_to_file: dict[str, str] = {}
    for tok, c in cast.items():
        if c.get("berkas"):
            token_to_file[tok] = c["berkas"]
    for s in sets.values():
        if s.get("token") and s.get("berkas"):
            token_to_file[s["token"]] = s["berkas"]
    file_to_token = {v: k for k, v in token_to_file.items() if v}
    return file_to_token, token_to_file


def parse_brief(folder: pathlib.Path) -> dict[str, str]:
    p = folder / "brief.md"
    data: dict[str, str] = {"Title": folder.name}
    if not p.exists():
        return data
    text = p.read_text(encoding="utf-8")
    m = re.search(r"^# Brief — (.+)$", text, re.M)
    if m:
        data["Title"] = m.group(1).strip()
    for k, v in re.findall(r"^\|\s*([^|]+)\s*\|\s*([^|]+)\s*\|$", text, re.M):
        k_s, v_s = k.strip(), v.strip()
        if k_s and v_s and not set(k_s) <= {"-"}:
            data[k_s] = v_s
    t_m = re.search(r"^Topik:\s*(.+)$", text, re.M)
    if t_m:
        data["Topik"] = t_m.group(1).strip()
    return data


def parse_konsep(folder: pathlib.Path) -> dict[str, Any]:
    p = folder / "konsep.md"
    out: dict[str, Any] = {"logline": "", "premis": [], "rubrik": "", "hook": ""}
    if not p.exists():
        return out
    text = p.read_text(encoding="utf-8")
    m_log = re.search(r"## Logline\s*\n(.*?)(?=\n## |\Z)", text, re.S)
    if m_log:
        out["logline"] = rata(m_log.group(1))
    m_prem = re.search(r"## Premis\s*\n(.*?)(?=\n## |\Z)", text, re.S)
    if m_prem:
        out["premis"] = [ln.strip() for ln in m_prem.group(1).splitlines() if re.match(r"^\s*\d+\.", ln)]
    m_hook = re.search(r"Dipilih user:\s*(.+)", text)
    if m_hook:
        out["hook"] = m_hook.group(1).strip()
    m_rub = re.search(r"## Skor rubrik\s*\n(.*?)(?=\n## |\Z)", text, re.S)
    if m_rub and m_rub.group(1).strip():
        out["rubrik"] = m_rub.group(1).strip().splitlines()[0]
    return out


def split_asset_prompt_and_avoid(prompt_text: str) -> tuple[str, str]:
    """Split an asset block into its positive prompt body and normalized Avoid negative prompt."""
    cleaned = prompt_text.strip()
    m = re.search(r"(?:^|\n)Avoid:\s*(.+)$", cleaned, re.S | re.I)
    if not m:
        return cleaned, ""
    positive = cleaned[: m.start()].strip()
    avoid = rata(m.group(1))
    return positive, avoid


def build_scene_elements(
    attachments: list[str],
    blk: str,
    file_to_token: dict[str, str],
    token_to_file: dict[str, str],
) -> tuple[list[dict[str, Any]], str]:
    """Map attached files to 1-based @Element slots and generate an @Element-mode prompt."""
    slots: list[dict[str, Any]] = []
    token_to_element: dict[str, str] = {}

    for fn in attachments:
        tok = file_to_token.get(fn, "")
        idx = len(slots) + 1
        elem = f"@Element{idx}"
        slots.append({"slot": idx, "file": fn, "token": tok, "element": elem})
        if tok:
            token_to_element[tok] = elem

    for tok in re.findall(TOKEN, blk):
        if tok not in token_to_element:
            idx = len(slots) + 1
            elem = f"@Element{idx}"
            slots.append({"slot": idx, "file": token_to_file.get(tok, ""), "token": tok, "element": elem})
            token_to_element[tok] = elem

    def _replace_tok(match: re.Match[str]) -> str:
        tok = match.group(1)
        return token_to_element.get(tok, match.group(0))

    element_prompt = re.sub(TOKEN, _replace_tok, blk)
    return slots, element_prompt


def extract_spoken_lines(text: str) -> list[tuple[str, str]]:
    """Extract (speaker, line) tuples using unified dialog regex (straight & curly quotes)."""
    return [(spk.strip(), line.strip()) for spk, line in DIALOG_LINE_RE.findall(text)]


def parse_episode_scenes(
    ep_dir: pathlib.Path,
    file_to_token: dict[str, str] | None = None,
    token_to_file: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Parse an episode folder's naskah, asset prompts, and video prompts with speech metrics."""
    f2t = file_to_token or {}
    t2f = token_to_file or {}
    ep_data: dict[str, Any] = {
        "name": ep_dir.name,
        "title": ep_dir.name.upper(),
        "shots": [],
        "risks": {},
        "assets": [],
        "reuse": "",
        "scenes": [],
    }
    naskah_shot_words: dict[str, int] = {}
    naskah_shot_lines: dict[str, list[tuple[str, str]]] = {}
    naskah_p = ep_dir / "naskah.md"
    if naskah_p.exists():
        ntext = naskah_p.read_text(encoding="utf-8")
        m_t = re.search(r"^# Naskah — (.+)$", ntext, re.M)
        if m_t:
            ep_data["title"] = m_t.group(1).strip()
        for sid, block_body in re.findall(r"\*\*(s\d+)\*\*(.*?)(?=\n\*\*(?:s\d+)\*\*|\n## |\Z)", ntext, re.S):
            quotes = re.findall(r'["“]([^"”]+)["”]', block_body)
            naskah_shot_words[sid] = sum(len(WORD_RE.findall(q)) for q in quotes)
            naskah_shot_lines[sid] = extract_spoken_lines(block_body)
        for s_ids, faktor, dec in re.findall(r"^\|\s*(s[\d,\s]+)\s*\|\s*([^|]+)\s*\|\s*([^|]+)\s*\|$", ntext, re.M):
            for sid in re.findall(r"s\d+", s_ids):
                ep_data["risks"][sid] = f"{faktor.strip()} ({dec.strip()})"
        for row in re.findall(
            r"^\|\s*(s\d+)\s*\|\s*(\d+)\s*s\s*\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|",
            ntext,
            re.M,
        ):
            sid = row[0].strip()
            dur_val = int(row[1])
            words = naskah_shot_words.get(sid, 0)
            ep_data["shots"].append(
                {
                    "id": sid,
                    "dur": dur_val,
                    "set": row[2].strip(),
                    "who": row[3].strip(),
                    "size": row[4].strip(),
                    "cam": row[5].strip(),
                    "dlg": row[6].strip(),
                    "spoken_lines": naskah_shot_lines.get(sid, []),
                    "words": words,
                    "wps": round(words / max(1, dur_val), 2),
                    "risk": ep_data["risks"].get(sid, ""),
                }
            )

    aset_p = ep_dir / "prompt-aset.md"
    if aset_p.exists():
        atext = aset_p.read_text(encoding="utf-8")
        r_m = re.search(r"^Pakai ulang.*$", atext, re.M)
        if r_m:
            ep_data["reuse"] = r_m.group(0)
        for sek in re.split(r"\n## ", atext)[1:]:
            kode = blok_kode(sek)
            if not kode:
                continue
            judul = sek.splitlines()[0].strip()
            simpan_m = re.search(r"Simpan sebagai: `([^`]+)` → token `" + TOKEN + "`", sek)
            raw_prompt = kode[0].strip()
            positive_prompt, avoid_prompt = split_asset_prompt_and_avoid(raw_prompt)
            ep_data["assets"].append(
                {
                    "title": judul,
                    "file": simpan_m.group(1) if simpan_m else "",
                    "token": simpan_m.group(2) if simpan_m else "",
                    "prompt": raw_prompt,
                    "positive_prompt": positive_prompt,
                    "negative_prompt": avoid_prompt,
                }
            )

    pv_p = ep_dir / "prompt-video.md"
    all_shot_bars: list[dict[str, Any]] = []
    if pv_p.exists():
        pvtext = pv_p.read_text(encoding="utf-8")
        for sek in re.split(r"\n## ", pvtext)[1:]:
            kode = blok_kode(sek)
            if not kode:
                continue
            judul = sek.splitlines()[0].strip()
            lamp_m = re.search(r"^Lampirkan:\s*(.+)$", sek, re.M)
            attachments = re.findall(r"`([^`]+)`", lamp_m.group(1)) if lamp_m else []
            dur_m = re.search(r"(\d+) detik", judul)
            dur = int(dur_m.group(1)) if dur_m else 0
            blk = kode[0].strip()
            shot_matches = list(re.finditer(r"^SHOT (\d+) \((\d+)-(\d+)s\)(?: — ([^—]+) —)?([^\n:]*)", blk, re.M))
            shot_bars = []
            for idx_sm, sm in enumerate(shot_matches):
                sn, a, b = int(sm.group(1)), int(sm.group(2)), int(sm.group(3))
                tag = sm.group(4).strip() if sm.group(4) else ""
                meta = sm.group(5).strip()
                end_pos = shot_matches[idx_sm + 1].start() if idx_sm + 1 < len(shot_matches) else len(blk)
                s_body = blk[sm.start() : end_pos]
                spoken_pairs = extract_spoken_lines(s_body)
                words = sum(len(WORD_RE.findall(ln)) for _spk, ln in spoken_pairs)
                sdur = max(1, b - a)
                bar_info = {
                    "n": sn,
                    "start": a,
                    "end": b,
                    "dur": b - a,
                    "tag": tag,
                    "meta": meta,
                    "spoken_lines": spoken_pairs,
                    "words": words,
                    "wps": round(words / sdur, 2),
                }
                shot_bars.append(bar_info)
                all_shot_bars.append(bar_info)
            element_slots, prompt_el = build_scene_elements(attachments, blk, f2t, t2f)
            ep_data["scenes"].append(
                {
                    "title": judul,
                    "dur": dur,
                    "attachments": attachments,
                    "element_slots": element_slots,
                    "shot_bars": shot_bars,
                    "prompt": blk,
                    "prompt_element_mode": prompt_el,
                }
            )

    if len(all_shot_bars) == len(ep_data["shots"]):
        for sh, bar in zip(ep_data["shots"], all_shot_bars):
            sh["words"] = bar["words"]
            sh["wps"] = bar["wps"]
            if bar["spoken_lines"]:
                sh["spoken_lines"] = bar["spoken_lines"]

    return ep_data


def has_unfilled_placeholders(text: str, allow_scene_action: bool = False) -> bool:
    """Detect unfilled template placeholders while ignoring HTML comments and valid action tokens."""
    cleaned = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    if allow_scene_action:
        cleaned = cleaned.replace("<aksi di scene ini>", "")
    if re.search(r"<[A-Za-z][^>\n]{0,60}>", cleaned):
        return True
    if re.search(r"^\s*\.\.\.\s*$", cleaned, re.M):
        return True
    return False
