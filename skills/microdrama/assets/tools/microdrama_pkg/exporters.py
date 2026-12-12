"""Multi-model JSON exporter and NLE/Voice timing exporter (SRT, WebVTT, CMX 3600 EDL)."""
from __future__ import annotations

import pathlib
import re
from typing import Any

from . import PLUGIN_VERSION
from .parser import (
    WORD_RE,
    baca_cast,
    baca_set,
    collect_asset_maps,
    iter_episode_dirs,
    load_project_config,
    parse_brief,
    parse_episode_scenes,
    parse_konsep,
)
from .policy_guard import (
    audit_project_flow_policy,
    audit_text_for_flow_policy,
    is_historical_project,
    plan_flow_clips,
)

EXPORT_TARGETS = ("generic", "flow", "kling", "seedance", "veo31", "sora2", "runway", "comfyui")
TIMING_FORMATS = ("srt", "vtt", "edl")


def adapt_scene_for_target(
    scene: dict[str, Any],
    target: str,
    ratio: str,
    historical_mode: bool = False,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build read-only model-adaptive payload preview without invoking any external API."""
    cfg = cfg or {}
    slots = scene.get("element_slots") or []
    prompt_raw = scene.get("prompt", "")
    custom_blocked = list(cfg.get("blocked_figures") or [])
    custom_allowed = list(cfg.get("allowed_names") or [])
    if target == "kling":
        return {
            "target": "kling",
            "mode": "multi_element_omni",
            "aspect_ratio": ratio,
            "duration_seconds": scene.get("dur", 0),
            "elements": [{"slot": s["element"], "file": s["file"], "token": s.get("token", "")} for s in slots],
            "prompt": scene.get("prompt_element_mode", prompt_raw),
        }
    if target == "seedance":
        prompt_sd = prompt_raw
        images = []
        for idx, s in enumerate(slots, start=1):
            tag = f"@Image{idx}"
            if s.get("token"):
                prompt_sd = prompt_sd.replace(f"[{s['token']}]", tag)
            images.append({"slot": tag, "file": s["file"], "token": s.get("token", "")})
        return {
            "target": "seedance",
            "mode": "all_round_reference",
            "aspect_ratio": ratio,
            "duration_seconds": scene.get("dur", 0),
            "reference_images": images,
            "prompt": prompt_sd,
        }
    if target == "flow":
        policy_audit = audit_text_for_flow_policy(
            prompt_raw,
            context="video",
            historical_mode=historical_mode,
            flow_target=True,
            custom_blocked=custom_blocked,
            custom_allowed=custom_allowed,
        )
        return {
            "target": "flow",
            "mode": "google_flow_ingredients_and_extend",
            "aspect_ratio": ratio,
            "duration_seconds": scene.get("dur", 0),
            "ingredients": [{"index": s["slot"], "file": s["file"], "token": s.get("token", "")} for s in slots],
            "flow_clip_plan": plan_flow_clips(scene.get("shot_bars", []), max_clip_s=8),
            "policy_audit": policy_audit,
            "policy_guidelines": [
                "Gunakan 3-panel character sheet tokoh fiktif biasa sebagai Ingredients (tanpa nama/kemiripan tokoh berpengaruh).",
                "Untuk konten sejarah, pertahankan framing non-likeness (tampak belakang, siluet, tangan/artefak) bila perlu merepresentasikan figur era.",
                "Setiap generasi Google Flow Veo 3.1 berdurasi 4-8 detik; sambung antar klip lewat Scene Extend atau First/Last Frame.",
            ],
            "prompt": prompt_raw,
        }
    if target == "veo31":
        policy_audit = audit_text_for_flow_policy(
            prompt_raw,
            context="video",
            historical_mode=historical_mode,
            flow_target=True,
            custom_blocked=custom_blocked,
            custom_allowed=custom_allowed,
        )
        return {
            "target": "veo31",
            "mode": "ingredients_to_video",
            "aspect_ratio": ratio,
            "duration_seconds": scene.get("dur", 0),
            "ingredients": [{"index": s["slot"], "file": s["file"], "token": s.get("token", "")} for s in slots],
            "flow_clip_plan": plan_flow_clips(scene.get("shot_bars", []), max_clip_s=8),
            "policy_audit": policy_audit,
            "prompt": prompt_raw,
        }
    if target == "sora2":
        cards = [
            {
                "card": sb["n"],
                "start_s": sb["start"],
                "end_s": sb["end"],
                "duration_s": sb["dur"],
                "summary": sb.get("meta", ""),
                "words": sb.get("words", 0),
                "wps": sb.get("wps", 0.0),
            }
            for sb in scene.get("shot_bars", [])
        ]
        return {
            "target": "sora2",
            "mode": "storyboard_cards",
            "aspect_ratio": ratio,
            "duration_seconds": scene.get("dur", 0),
            "storyboard_cards": cards,
            "reference_files": [s["file"] for s in slots],
            "prompt": prompt_raw,
        }
    if target == "runway":
        return {
            "target": "runway",
            "mode": "gen45_references",
            "aspect_ratio": ratio,
            "duration_seconds": scene.get("dur", 0),
            "reference_images": [s["file"] for s in slots],
            "prompt": prompt_raw,
        }
    if target == "comfyui":
        return {
            "target": "comfyui",
            "mode": "wan_ltx_i2v_blueprint",
            "aspect_ratio": ratio,
            "duration_seconds": scene.get("dur", 0),
            "positive_prompt": prompt_raw,
            "reference_images": [s["file"] for s in slots],
            "recommended_nodes": ["LoadImage", "CLIPTextEncode", "WanVideoSampler/LTXVSampler", "VHS_VideoCombine"],
        }
    return {
        "target": "generic",
        "aspect_ratio": ratio,
        "duration_seconds": scene.get("dur", 0),
        "attachments": scene.get("attachments", []),
        "prompt": prompt_raw,
    }


def build_export_bundle(folder: pathlib.Path, verifier_module: Any, target: str = "generic") -> dict[str, Any]:
    """Package locked bible (including VOICE profiles), pacing metrics, and model-adaptive prompts into JSON."""
    if target not in EXPORT_TARGETS:
        raise ValueError(f"Target export tidak dikenal: {target!r}. Pilihan: {', '.join(EXPORT_TARGETS)}")
    cfg = load_project_config(folder)
    brief = parse_brief(folder)
    konsep_p = folder / "konsep.md"
    konsep_text = konsep_p.read_text(encoding="utf-8") if konsep_p.exists() else ""
    historical_mode = is_historical_project(brief, cfg, konsep_text)
    konsep = parse_konsep(folder)
    cast = baca_cast(folder)
    sets = baca_set(folder)
    f2t, t2f = collect_asset_maps(folder)
    ep_dirs = iter_episode_dirs(folder)
    ratio = brief.get("Rasio", "")
    episodes = []
    for ep in ep_dirs:
        ep_data = parse_episode_scenes(ep, file_to_token=f2t, token_to_file=t2f)
        for sc in ep_data.get("scenes", []):
            sc["target_adapter"] = adapt_scene_for_target(
                sc,
                target=target,
                ratio=ratio,
                historical_mode=historical_mode,
                cfg=cfg,
            )
        episodes.append(ep_data)
    report = verifier_module.run_checks(folder, strict=False)
    policy_report = audit_project_flow_policy(folder, target_model=target)

    return {
        "schema_version": "microdrama.export.v2",
        "plugin_version": PLUGIN_VERSION,
        "target_model": target,
        "historical_mode": historical_mode,
        "google_flow_policy": policy_report,
        "project": {
            "slug": folder.name,
            "title": brief.get("Title", folder.name),
            "format": brief.get("Format", ""),
            "aspect_ratio_ui_setting": ratio,
            "duration_target": brief.get("Durasi", ""),
            "dialogue_language": brief.get("Bahasa dialog", ""),
            "look": brief.get("Look", ""),
            "topic": brief.get("Topik", ""),
        },
        "concept": konsep,
        "bible": {
            "cast": {
                tok: {
                    "name": c["nama"],
                    "file": c.get("berkas", ""),
                    "description": c["panjang"].strip(),
                    "voice": c.get("voice", ""),
                }
                for tok, c in cast.items()
            },
            "sets_and_props": {
                name: {
                    "token": s.get("token", ""),
                    "file": s.get("berkas", ""),
                    "mode": "plated" if s.get("berkas") else "text_only",
                    "description": s["blok"].strip(),
                }
                for name, s in sets.items()
            },
        },
        "verifier": {
            "status": report["status"],
            "errors": report["errors"],
            "warnings": report["warnings"],
        },
        "episodes": episodes,
    }


def _fmt_srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    hrs, rem = divmod(ms, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, millis = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def _fmt_vtt_time(seconds: float) -> str:
    return _fmt_srt_time(seconds).replace(",", ".")


def _fmt_smpte_time(seconds: float, fps: int = 24) -> str:
    total_frames = int(round(seconds * fps))
    frames = total_frames % fps
    total_secs = total_frames // fps
    hrs, rem = divmod(total_secs, 3600)
    mins, secs = divmod(rem, 60)
    return f"{hrs:02d}:{mins:02d}:{secs:02d}:{frames:02d}"


def _split_shot_cues(sh: dict[str, Any], start_s: float, dur_s: float) -> list[tuple[float, float, str]]:
    """Split multi-line or multi-sentence dialogue inside a shot proportionally by word count."""
    spoken_pairs: list[tuple[str, str]] = sh.get("spoken_lines") or []
    entries: list[str] = []
    if spoken_pairs:
        for spk, line in spoken_pairs:
            entries.append(f"{spk}: {line}")
    else:
        dlg = str(sh.get("dlg", "")).strip()
        if not dlg or dlg.lower() in {"—", "-", "(diam)", "diam"}:
            return []
        parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", dlg) if p.strip()]
        entries = parts or [dlg]

    weights = [max(1, len(WORD_RE.findall(e))) for e in entries]
    total_w = sum(weights)
    cues: list[tuple[float, float, str]] = []
    cur = start_s
    for idx, (text, w) in enumerate(zip(entries, weights)):
        seg_dur = (dur_s * w / total_w) if idx < len(entries) - 1 else (start_s + dur_s - cur)
        cues.append((cur, cur + seg_dur, text))
        cur += seg_dur
    return cues


def export_timings(
    folder: pathlib.Path,
    fmt: str = "srt",
    ep_filter: str | None = None,
    out_dir: pathlib.Path | None = None,
    fps: int = 24,
) -> list[pathlib.Path]:
    """Export per-episode timing sheets in SRT, WebVTT (.vtt), or CMX 3600 EDL (.edl)."""
    fmt = fmt.lower()
    if fmt not in TIMING_FORMATS:
        raise ValueError(f"Format tidak dikenal: {fmt!r}. Pilihan: {', '.join(TIMING_FORMATS)}")

    target_dir = out_dir if out_dir else (folder / fmt)
    target_dir.mkdir(parents=True, exist_ok=True)
    ep_dirs = iter_episode_dirs(folder)
    if ep_filter:
        ep_dirs = [p for p in ep_dirs if p.name == ep_filter]
        if not ep_dirs:
            raise FileNotFoundError(f"Episode '{ep_filter}' tidak ditemukan di {folder}")

    written: list[pathlib.Path] = []
    for ep in ep_dirs:
        ep_data = parse_episode_scenes(ep)
        out_path = target_dir / f"{ep.name}.{fmt}"
        if fmt == "edl":
            lines = [f"TITLE: {ep_data['title']}", "FCM: NON-DROP FRAME", ""]
            cursor = 0.0
            for idx, sh in enumerate(ep_data.get("shots", []), start=1):
                dur = float(sh.get("dur", 0))
                src_in = _fmt_smpte_time(0.0, fps)
                src_out = _fmt_smpte_time(dur, fps)
                rec_in = _fmt_smpte_time(cursor, fps)
                rec_out = _fmt_smpte_time(cursor + dur, fps)
                lines.append(f"{idx:03d}  AX       V     C        {src_in} {src_out} {rec_in} {rec_out}")
                lines.append(f"* FROM CLIP NAME: {ep.name}_{sh['id']}.mp4")
                comment = f"{sh['id']} | {sh['set']} | {sh['size']} | {sh['cam']}"
                lines.append(f"* COMMENT: {comment}")
                lines.append("")
                cursor += dur
            out_path.write_text("\n".join(lines), encoding="utf-8")
        else:
            cues_out: list[str] = ["WEBVTT\n"] if fmt == "vtt" else []
            cue_idx = 1
            cursor = 0.0
            for sh in ep_data.get("shots", []):
                dur = float(sh.get("dur", 0))
                for c_start, c_end, text in _split_shot_cues(sh, cursor, dur):
                    if fmt == "vtt":
                        cues_out.append(f"{_fmt_vtt_time(c_start)} --> {_fmt_vtt_time(c_end)}\n{text}\n")
                    else:
                        cues_out.append(f"{cue_idx}\n{_fmt_srt_time(c_start)} --> {_fmt_srt_time(c_end)}\n{text}\n")
                    cue_idx += 1
                cursor += dur
            out_path.write_text("\n".join(cues_out), encoding="utf-8")
        written.append(out_path)
    return written
