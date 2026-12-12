"""Google Flow Prominent-People & Historical Content Policy Guard for Microdrama v4.1.

Detects real historical, political, religious, and public figure names, likeness cues,
iconic leader proxies, and historical-generation safety risks before any prompt is
submitted to Google Flow (Imagen 4 / Nano Banana / Veo 3.1), while guiding creators
toward policy-compliant historical dramatization (original fictional period witnesses,
non-likeness framing, archival sets, and 4-8s clip segmentation).

Zero external dependencies (Python 3.10+ stdlib only).
"""
from __future__ import annotations

import pathlib
import re
from typing import Any

from .parser import (
    baca_cast,
    blok_kode,
    iter_episode_dirs,
    load_project_config,
    parse_brief,
    rata,
)

HISTORICAL_SIGNALS_RE = re.compile(
    r"(?:"
    r"\b(?:sejarah|historical|kolonial|colonial|kemerdekaan|independence|kerajaan|kingdom|"
    r"majapahit|mataram|sriwijaya|nusantara|voc|hindia belanda|dutch east indies|"
    r"pendudukan jepang|japanese occupation|revolusi|revolution|perang dunia|world war|"
    r"ancient|medieval|victorian|dinasti|dynasty|pahlawan|biografi|biography|biopic|"
    r"proklamasi|proclamation|keraton|kesultanan|sultanate|emperors?|empire)\b"
    r"|\b1[0-8]\d{2}\b"
    r"|\b19[0-7]\d\b"
    r"|\babad ke-\d+\b"
    r"|\b\d{1,2}(?:st|nd|rd|th)?\s+century\b"
    r")",
    re.I,
)

# Tier 1a: Unambiguous real prominent figures (Indonesian & global) blocked across all contexts,
# including inside Avoid: clauses (because Flow's safety classifier blocks named prominent figures anywhere).
PROMINENT_FIGURES_ALWAYS: tuple[str, ...] = (
    # Indonesian historical, political, cultural, and religious figures
    "soekarno",
    "sukarno",
    "bung karno",
    "mohammad hatta",
    "moh. hatta",
    "moh hatta",
    "bung hatta",
    "pangeran diponegoro",
    "diponegoro",
    "jenderal sudirman",
    "jenderal soedirman",
    "panglima sudirman",
    "sudirman",
    "soedirman",
    "raden adjeng kartini",
    "r.a. kartini",
    "ra kartini",
    "ibu kartini",
    "cut nyak dien",
    "cut nyak dhien",
    "cut meutia",
    "ki hajar dewantara",
    "ki hadjar dewantara",
    "tuanku imam bonjol",
    "imam bonjol",
    "sultan hasanuddin",
    "sultan agung",
    "sultan ageng tirtayasa",
    "pattimura",
    "kapitan pattimura",
    "thomas matulessy",
    "bung tomo",
    "gajah mada",
    "hayam wuruk",
    "ken arok",
    "ken dedes",
    "ratu kalinyamat",
    "prabu siliwangi",
    "tan malaka",
    "sutan sjahrir",
    "sutan syahrir",
    "ahmad yani",
    "jenderal ahmad yani",
    "soeharto",
    "suharto",
    "b.j. habibie",
    "bj habibie",
    "habibie",
    "abdurrahman wahid",
    "gus dur",
    "megawati soekarnoputri",
    "megawati",
    "susilo bambang yudhoyono",
    "joko widodo",
    "jokowi",
    "prabowo subianto",
    "prabowo",
    "ahmad dahlan",
    "hasyim asy'ari",
    "hasyim asyari",
    "wali songo",
    "sunan kalijaga",
    "sunan ampel",
    "sunan gunung jati",
    "sunan bonang",
    "sunan kudus",
    "sunan giri",
    "sunan muria",
    "sunan drajat",
    "sunan gresik",
    "chairil anwar",
    "w.r. supratman",
    "raden saleh",
    "teuku umar",
    "sisingamangaraja",
    "pangeran antasari",
    "dewi sartika",
    "tjokroaminoto",
    "agus salim",
    "mohammad yamin",
    "frans kaisiepo",
    "sam ratulangi",
    "otto iskandar dinata",
    "mohammad natsir",
    "buya hamka",
    # Global historical, political, scientific, artistic, and public figures
    "napoleon bonaparte",
    "napoleon",
    "julius caesar",
    "cleopatra",
    "alexander the great",
    "genghis khan",
    "abraham lincoln",
    "george washington",
    "thomas jefferson",
    "benjamin franklin",
    "winston churchill",
    "franklin roosevelt",
    "john f. kennedy",
    "martin luther king",
    "mahatma gandhi",
    "nelson mandela",
    "queen elizabeth",
    "queen victoria",
    "king charles",
    "king louis xiv",
    "marie antoinette",
    "adolf hitler",
    "hitler",
    "joseph stalin",
    "stalin",
    "vladimir lenin",
    "lenin",
    "mao zedong",
    "benito mussolini",
    "mussolini",
    "karl marx",
    "che guevara",
    "albert einstein",
    "einstein",
    "nikola tesla",
    "isaac newton",
    "galileo galilei",
    "leonardo da vinci",
    "michelangelo",
    "marie curie",
    "charles darwin",
    "william shakespeare",
    "shakespeare",
    "mozart",
    "beethoven",
    "aristotle",
    "socrates",
    "plato",
    "confucius",
    "salahuddin al-ayyubi",
    "saladin",
    "mehmed ii",
    "muhammad al-fatih",
    "suleiman the magnificent",
    "tokugawa ieyasu",
    "oda nobunaga",
    "barack obama",
    "donald trump",
    "joe biden",
    "vladimir putin",
    "xi jinping",
    "kim jong un",
    "elon musk",
    "steve jobs",
    "bill gates",
    "mark zuckerberg",
    "taylor swift",
    "michael jackson",
    "elvis presley",
    "marilyn monroe",
    "audrey hepburn",
    "charlie chaplin",
    "bruce lee",
    "muhammad ali",
)

# Tier 1b: Single-word surnames/titles that could appear in modern fictional names,
# blocked strictly when historical_mode=True.
PROMINENT_FIGURES_HISTORICAL_ONLY: tuple[str, ...] = (
    "kartini",
    "hatta",
    "sutomo",
    "caesar",
    "lincoln",
    "churchill",
    "gandhi",
    "mandela",
    "tesla",
    "newton",
    "galileo",
    "darwin",
    "antasari",
    "hamka",
    "soepomo",
    "supomo",
    "obama",
    "trump",
    "putin",
    "biden",
    "musk",
)

# Explicit policy-safe declarations that must NOT trigger Tier 2 likeness false positives.
SAFE_DECLARATION_RE = re.compile(
    r"(?:"
    r"not based on any real historical or public figure(?:\s+likeness)?"
    r"|no real historical or public figure(?:\s+likeness)?"
    r"|not a real historical(?: or public)? figure"
    r"|no real public figure(?:\s+likeness)?"
    r"|no celebrity likeness"
    r"|not a celebrity"
    r")",
    re.I,
)

# Tier 2a: Likeness & impersonation phrasing inside positive prompt body.
LIKENESS_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\blooks like\b", "frasa kemiripan wajah 'looks like' memicu filter kemiripan tokoh"),
    (r"\bresembling\b", "frasa 'resembling' memicu filter kemiripan tokoh"),
    (r"\bin the likeness of\b", "frasa 'in the likeness of' melanggar kebijakan kemiripan tokoh"),
    (r"\bspitting image of\b", "frasa 'spitting image of' melanggar kebijakan kemiripan tokoh"),
    (r"\bcelebrity lookalike\b", "frasa 'celebrity lookalike' ditolak oleh Google Flow"),
    (r"\bdeepfake of\b", "frasa 'deepfake of' melanggar kebijakan"),
    (r"\bimpersonating\b", "frasa 'impersonating' melanggar kebijakan"),
    (r"\bbiopic of\b", "frasa 'biopic of' mengarahkan model merekonstruksi wajah tokoh nyata"),
    (r"\bactual face of\b", "frasa 'actual face of' meminta kemiripan wajah nyata"),
    (r"\breal historical figure\b", "frasa 'real historical figure' di prompt memicu blokir tokoh berpengaruh"),
    (r"\breal-life public figure\b", "frasa 'real-life public figure' memicu blokir tokoh berpengaruh"),
    (r"\bfamous politician\b", "frasa 'famous politician' memicu blokir tokoh berpengaruh"),
    (r"\bfamous historical leader\b", "frasa 'famous historical leader' memicu blokir tokoh berpengaruh"),
    (r"\bfounding father\b", "frasa 'founding father' memicu asosiasi tokoh berpengaruh"),
    (r"\bproklamator\b", "kata 'proklamator' memicu asosiasi tokoh proklamasi nyata"),
    (r"\bfirst president of\b", "frasa 'first president of' memicu asosiasi kepala negara nyata"),
    (r"\bpresident of indonesia\b", "frasa 'president of indonesia' memicu asosiasi kepala negara nyata"),
    (r"\bpresident of the united states\b", "frasa 'president of the united states' memicu asosiasi kepala negara nyata"),
    (r"\bprime minister of\b", "frasa 'prime minister of' memicu asosiasi pejabat publik nyata"),
    (r"\bpahlawan nasional\b", "frasa 'pahlawan nasional' di dalam blok prompt memicu filter tokoh sejarah nyata"),
)

# Tier 2b: Iconic visual-proxy combinations that act as disguised prominent-figure likenesses.
PROXY_COMBOS: tuple[tuple[re.Pattern[str], re.Pattern[str], str], ...] = (
    (
        re.compile(r"\b(white safari|safari uniform|peci)\b", re.I),
        re.compile(r"\b(proclamation|proklamasi|president|founding father)\b", re.I),
        "kombinasi visual safari/peci + proklamasi/presiden mengarah ke rekonstruksi ikon tokoh proklamator nyata",
    ),
    (
        re.compile(r"\b(bamboo litter|tandu)\b", re.I),
        re.compile(r"\b(guerrilla|gerilya|general|panglima|commander)\b", re.I),
        "kombinasi tandu bambu + panglima/gerilya mengarah ke rekonstruksi ikon panglima sejarah nyata",
    ),
    (
        re.compile(r"\b(prophet|nabi|rasulullah)\b", re.I),
        re.compile(r"\b(face|portrait|close-up|character reference|sheet|photorealistic)\b", re.I),
        "penggambaran wajah/potret tokoh keagamaan suci berisiko melanggar kebijakan tokoh & sensitivitas",
    ),
)

# Tier 3: Advisory warnings
LEADER_TITLE_RE = re.compile(
    r"\b(president|prime minister|emperor|empress|monarch|king|queen|sultan|general|commander|pangeran|jenderal|panglima|presiden)\b",
    re.I,
)
FICTIONAL_ANCHOR_RE = re.compile(
    r"\b(original fictional|fictional character|ordinary non-famous|non-celebrity|not based on any real|invented character)\b",
    re.I,
)
GRAPHIC_VIOLENCE_RE = re.compile(
    r"\b(gore|blood gushing|blood splatter|decapitated|beheaded|mutilated|dismembered|corpse|dead bodies|massacre|torture|swastika|nazi|concentration camp)\b",
    re.I,
)
MINOR_RISK_RE = re.compile(
    r"(?:\b(toddler|infant|baby|young child|young boy|young girl|schoolchild|minor)\b|\b([1-9]|1[0-7])\s+years?\s+old\b)",
    re.I,
)


def _compile_name_pattern(term: str) -> re.Pattern[str]:
    escaped = re.escape(term.strip())
    return re.compile(rf"(?<!\w){escaped}(?!\w)", re.I)


def _strip_avoid_clause(text: str) -> str:
    """Return positive prompt text excluding the trailing Avoid:/Negative section."""
    m = re.search(r"(?:^|\n)\s*Avoid\s*:", text, re.I)
    if not m:
        return text
    return text[: m.start()]


def is_historical_project(
    brief: dict[str, str],
    cfg: dict[str, Any] | None = None,
    konsep_text: str = "",
) -> bool:
    """Determine whether historical-content policy guards apply to this project."""
    cfg = cfg or {}
    explicit = cfg.get("historical_mode", "auto")
    if isinstance(explicit, bool):
        return explicit
    if isinstance(explicit, str) and explicit.strip().lower() in {"true", "yes", "on", "1"}:
        return True
    if isinstance(explicit, str) and explicit.strip().lower() in {"false", "no", "off", "0"}:
        return False

    haystack_parts = [
        brief.get("Title", ""),
        brief.get("Topik", ""),
        brief.get("Look", ""),
        brief.get("Format", ""),
        konsep_text,
    ]
    return bool(HISTORICAL_SIGNALS_RE.search("\n".join(haystack_parts)))


def audit_text_for_flow_policy(
    text: str,
    *,
    context: str = "prompt",
    historical_mode: bool = False,
    flow_target: bool = False,
    custom_blocked: list[str] | tuple[str, ...] | None = None,
    custom_allowed: list[str] | tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """Audit a single text block for Google Flow Prominent-People & Historical Policy safety."""
    allowed_set = {str(x).strip().lower() for x in (custom_allowed or []) if str(x).strip()}
    violations: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    seen_matches: set[str] = set()

    # Tier 1: Real prominent figure names & custom blocked figures checked across FULL text (including Avoid:)
    candidates: list[tuple[str, str]] = [(n, "prominent_figure") for n in PROMINENT_FIGURES_ALWAYS]
    if historical_mode:
        candidates.extend((n, "historical_figure") for n in PROMINENT_FIGURES_HISTORICAL_ONLY)
    for extra in custom_blocked or []:
        cleaned = str(extra).strip()
        if cleaned:
            candidates.append((cleaned, "custom_blocked_figure"))

    for term, cat in candidates:
        if term.lower() in allowed_set:
            continue
        m = _compile_name_pattern(term).search(text)
        if m:
            key = f"T1:{m.group(0).lower()}"
            if key in seen_matches:
                continue
            seen_matches.add(key)
            violations.append(
                {
                    "code": "FLOW_PROMINENT_FIGURE",
                    "category": cat,
                    "matched": m.group(0),
                    "reason": (
                        f"Google Flow Policy: menyebut nama tokoh nyata/berpengaruh '{m.group(0)}' "
                        "(termasuk di daftar Avoid) akan memicu penolakan kebijakan gambar tokoh berpengaruh."
                    ),
                    "fix": (
                        "Ganti dengan tokoh fiktif/saksi era sejarah yang orisinal (mis. operator telegraf, "
                        "juru tulis, kurir) atau ceritakan dampak sejarah lewat artefak, tangan, atau siluet tanpa kemiripan wajah nyata."
                    ),
                }
            )

    # Positive body with Avoid: stripped and explicit safe-negation phrases masked out
    positive_raw = _strip_avoid_clause(text)
    positive_clean = SAFE_DECLARATION_RE.sub(" ", positive_raw)

    # Tier 2a: Likeness & impersonation patterns
    for pat, msg in LIKENESS_PATTERNS:
        m = re.search(pat, positive_clean, re.I)
        if m:
            if m.group(0).lower() in allowed_set:
                continue
            key = f"T2:{m.group(0).lower()}"
            if key in seen_matches:
                continue
            seen_matches.add(key)
            violations.append(
                {
                    "code": "FLOW_LIKENESS_CUE",
                    "category": "likeness_cue",
                    "matched": m.group(0),
                    "reason": f"Google Flow Policy: {msg} ('{m.group(0)}').",
                    "fix": (
                        "Hapus instruksi kemiripan tokoh nyata; kunci identitas lewat deskripsi fisik fiktif biasa "
                        "dan tambahkan 'Original fictional period character, ordinary non-famous face, not based on any real historical or public figure.'"
                    ),
                }
            )

    # Tier 2b: Iconic visual-proxy combinations
    for pat_a, pat_b, msg in PROXY_COMBOS:
        ma = pat_a.search(positive_clean)
        mb = pat_b.search(positive_clean)
        if ma and mb:
            matched_pair = f"{ma.group(0)} + {mb.group(0)}"
            key = f"T2P:{matched_pair.lower()}"
            if key in seen_matches:
                continue
            seen_matches.add(key)
            violations.append(
                {
                    "code": "FLOW_ICONIC_PROXY",
                    "category": "iconic_proxy",
                    "matched": matched_pair,
                    "reason": f"Google Flow Policy: {msg} ({matched_pair}).",
                    "fix": (
                        "Hindari kombinasi ikonografi pemimpin nyata; gunakan sudut pandang saksi biasa, "
                        "tangan pada dokumen/alat era tersebut, atau set ruangan kosong tanpa kemiripan figur nyata."
                    ),
                }
            )

    # Tier 3a: Historical leader title on character sheet without fictional anchor
    if historical_mode and context in {"asset_sheet", "cast"}:
        m_title = LEADER_TITLE_RE.search(positive_clean)
        if m_title and not FICTIONAL_ANCHOR_RE.search(positive_raw):
            warnings.append(
                {
                    "code": "FLOW_TITLE_ANCHOR",
                    "category": "historical_title_risk",
                    "matched": m_title.group(0),
                    "reason": (
                        f"Gelar kekuasaan historis '{m_title.group(0)}' pada sheet/cast tanpa penegasan karakter fiktif "
                        "berisiko ditolak oleh classifier tokoh berpengaruh Google Flow."
                    ),
                    "fix": (
                        "Tambahkan frasa pengunci 'Original fictional period character, ordinary non-famous face, "
                        "not based on any real historical or public figure.' di bentuk panjang tokoh."
                    ),
                }
            )

    # Tier 3b: Graphic historical violence / hate-symbol triggers
    m_vio = GRAPHIC_VIOLENCE_RE.search(positive_clean)
    if m_vio:
        warnings.append(
            {
                "code": "FLOW_HISTORICAL_SAFETY",
                "category": "graphic_or_hate_symbol",
                "matched": m_vio.group(0),
                "reason": (
                    f"Istilah sensitif sejarah/kekerasan '{m_vio.group(0)}' berisiko memicu penolakan safety filter Google Flow."
                ),
                "fix": "Ganti dengan penceritaan tidak langsung lewat properti, bayangan, suara, atau ekspresi saksi.",
            }
        )

    # Tier 3c: Google Flow photorealistic minor risk
    if flow_target and context in {"cast", "asset_sheet"}:
        m_min = MINOR_RISK_RE.search(positive_clean)
        if m_min:
            warnings.append(
                {
                    "code": "FLOW_MINOR_RISK",
                    "category": "photorealistic_minor",
                    "matched": m_min.group(0),
                    "reason": (
                        f"Deskripsi usia/subjek di bawah umur ('{m_min.group(0)}') sering mendapat pembatasan ketat "
                        "pada generator fotorealistik Google Flow."
                    ),
                    "fix": "Gunakan aktor dewasa/dewasa muda jika memungkinkan atau sampaikan sudut pandang lewat objek/suara.",
                }
            )

    recommendations: list[str] = []
    if violations:
        recommendations.append(
            "Gunakan pola 'Saksi Era Sejarah' (tokoh fiktif biasa dengan 6 atribut fisik biasa) dan hindari nama tokoh sejarah nyata di seluruh blok termasuk Avoid:."
        )
    if historical_mode and not violations:
        recommendations.append(
            "Mode sejarah aman aktif: gunakan framing non-likeness (tampak belakang, siluet, close-up tangan/artefak) jika perlu merepresentasikan peristiwa bersejarah."
        )

    return {
        "flow_safe": len(violations) == 0,
        "violations": violations,
        "warnings": warnings,
        "recommendations": recommendations,
    }


def plan_flow_clips(shot_bars: list[dict[str, Any]], max_clip_s: int = 8) -> list[dict[str, Any]]:
    """Segment a 4-30s Microdrama scene into Google Flow Veo 3.1 4-8s clip steps."""
    if not shot_bars:
        return []

    clips: list[dict[str, Any]] = []
    cur_shots: list[int] = []
    cur_start: int | None = None
    cur_end: int = 0

    for sb in shot_bars:
        sn = int(sb["n"])
        a = int(sb["start"])
        b = int(sb["end"])
        dur = max(1, b - a)
        if cur_start is None:
            cur_start = a
            cur_end = b
            cur_shots = [sn]
            continue

        if (b - cur_start) <= max_clip_s:
            cur_end = b
            cur_shots.append(sn)
        else:
            clip_idx = len(clips) + 1
            clips.append(
                {
                    "clip_index": clip_idx,
                    "start_s": cur_start,
                    "end_s": cur_end,
                    "duration_s": cur_end - cur_start,
                    "shots": cur_shots,
                    "workflow_step": "ingredients_to_video" if clip_idx == 1 else "scene_extend_or_first_last_frame",
                    "needs_shot_split": (cur_end - cur_start) > max_clip_s,
                }
            )
            cur_start = a
            cur_end = b
            cur_shots = [sn]

    if cur_start is not None:
        clip_idx = len(clips) + 1
        clips.append(
            {
                "clip_index": clip_idx,
                "start_s": cur_start,
                "end_s": cur_end,
                "duration_s": cur_end - cur_start,
                "shots": cur_shots,
                "workflow_step": "ingredients_to_video" if clip_idx == 1 else "scene_extend_or_first_last_frame",
                "needs_shot_split": (cur_end - cur_start) > max_clip_s,
            }
        )
    return clips


def audit_project_flow_policy(
    folder: pathlib.Path,
    *,
    target_model: str | None = None,
    force_historical: bool = False,
) -> dict[str, Any]:
    """Run full Google Flow Prominent-People & Historical Policy audit across a project folder."""
    cfg = load_project_config(folder)
    brief = parse_brief(folder)
    konsep_p = folder / "konsep.md"
    konsep_text = konsep_p.read_text(encoding="utf-8") if konsep_p.exists() else ""

    historical_mode = True if force_historical else is_historical_project(brief, cfg, konsep_text)
    resolved_target = (target_model or str(cfg.get("target_model", "generic"))).lower()
    flow_target = resolved_target in {"flow", "veo31"}
    custom_blocked = list(cfg.get("blocked_figures") or [])
    custom_allowed = list(cfg.get("allowed_names") or [])

    findings: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    def _collect(location: str, res: dict[str, Any]) -> None:
        for v in res["violations"]:
            findings.append({"location": location, **v})
        for w in res["warnings"]:
            warnings.append({"location": location, **w})

    # Audit brief & konsep (only real prominent figure names/likenesses)
    if (folder / "brief.md").exists():
        _collect(
            "brief.md",
            audit_text_for_flow_policy(
                (folder / "brief.md").read_text(encoding="utf-8"),
                context="brief",
                historical_mode=historical_mode,
                flow_target=flow_target,
                custom_blocked=custom_blocked,
                custom_allowed=custom_allowed,
            ),
        )
    if konsep_p.exists():
        _collect(
            "konsep.md",
            audit_text_for_flow_policy(
                konsep_text,
                context="konsep",
                historical_mode=historical_mode,
                flow_target=flow_target,
                custom_blocked=custom_blocked,
                custom_allowed=custom_allowed,
            ),
        )

    cast = baca_cast(folder)
    for c in cast.values():
        _collect(
            f"cast.md [{c['nama']}]",
            audit_text_for_flow_policy(
                f"{c['nama']}\n{c['panjang']}\n{c['pendek']}",
                context="cast",
                historical_mode=historical_mode,
                flow_target=flow_target,
                custom_blocked=custom_blocked,
                custom_allowed=custom_allowed,
            ),
        )

    for ep in iter_episode_dirs(folder):
        aset_p = ep / "prompt-aset.md"
        if aset_p.exists():
            atext = aset_p.read_text(encoding="utf-8")
            for sek in re.split(r"\n## ", atext)[1:]:
                kode = blok_kode(sek)
                if not kode:
                    continue
                judul = sek.splitlines()[0].strip()
                ctx = "asset_sheet" if "sheet karakter" in judul.lower() else "asset_plate"
                _collect(
                    f"{ep.name}/prompt-aset.md [{judul}]",
                    audit_text_for_flow_policy(
                        kode[0],
                        context=ctx,
                        historical_mode=historical_mode,
                        flow_target=flow_target,
                        custom_blocked=custom_blocked,
                        custom_allowed=custom_allowed,
                    ),
                )

        pv_p = ep / "prompt-video.md"
        if pv_p.exists():
            pvtext = pv_p.read_text(encoding="utf-8")
            for sek in re.split(r"\n## ", pvtext)[1:]:
                kode = blok_kode(sek)
                if not kode:
                    continue
                judul = sek.splitlines()[0].strip()
                blk = kode[0]
                _collect(
                    f"{ep.name}/prompt-video.md [{judul}]",
                    audit_text_for_flow_policy(
                        blk,
                        context="video",
                        historical_mode=historical_mode,
                        flow_target=flow_target,
                        custom_blocked=custom_blocked,
                        custom_allowed=custom_allowed,
                    ),
                )
                if resolved_target == "flow":
                    m_dur = re.search(r"^(\d+)-second scene", rata(blk), re.I) or re.search(r"(\d+)\s+detik", judul)
                    if m_dur and int(m_dur.group(1)) > 8:
                        warnings.append(
                            {
                                "location": f"{ep.name}/prompt-video.md [{judul}]",
                                "code": "FLOW_CLIP_DURATION",
                                "category": "clip_duration",
                                "matched": f"{m_dur.group(1)}s",
                                "reason": f"Durasi scene {m_dur.group(1)}s melebihi batas 8 detik per generate di Google Flow Veo 3.1.",
                                "fix": "Gunakan `export --target flow` untuk rencana pemecahan Scene Extend 4-8s atau pecah di naskah.md.",
                            }
                        )

    return {
        "status": "ok" if not findings else "error",
        "folder": str(folder),
        "historical_mode": historical_mode,
        "target_model": resolved_target,
        "flow_safe": len(findings) == 0,
        "violation_count": len(findings),
        "warning_count": len(warnings),
        "findings": findings,
        "warnings": warnings,
        "safe_patterns": [
            "Saksi Fiksi Era Sejarah (tokoh biasa fiktif + 'Original fictional period character, ordinary non-famous face, not based on any real historical or public figure.')",
            "Framing Non-Likeness (tampak belakang, siluet di balik tirai, close-up tangan mengetik/menulis, bayangan)",
            "Set Plate & Artefak Arsip Kosong (24mm, absolutely no people, stempel/kawat/arsip tanpa nama tokoh nyata)",
            "Pecah klip Google Flow Veo 3.1 per 4-8 detik lewat Ingredients-to-Video & Scene Extend",
        ],
    }
