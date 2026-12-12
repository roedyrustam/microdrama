"""Live Production Studio HTML generator (board.html v4.1) for Microdrama.

Features:
- Live Studio toolbar auto-enabled when served via `microdrama serve` (Sync, Re-Check, Rebuild, Export)
- Interactive Model Target Switcher (Generic, Google Flow, Kling @Element, Seedance @Image, Veo 3.1, Sora 2, Runway, ComfyUI)
- Google Flow Prominent-People & Historical Policy Safety Badge
- VOICE profile display in Cast Bible cards
- Config-driven WPS pacing warnings (.microdramarc.json)
- Local image, MP4 clip, and dissect contact-sheet previews
- Persistent status tracking via `/api/state` (.microdrama-state.json) with `localStorage` fallback
- Interactive 26-symptom post-gen diagnosis search
"""
from __future__ import annotations

import html
import json
import pathlib
from typing import Any

from .exporters import EXPORT_TARGETS, adapt_scene_for_target
from .parser import (
    MAX_WPS,
    baca_cast,
    baca_set,
    collect_asset_maps,
    iter_episode_dirs,
    load_project_config,
    parse_brief,
    parse_episode_scenes,
    parse_konsep,
)
from .policy_guard import audit_project_flow_policy


def _find_local_media_preview(folder: pathlib.Path, ep_name: str, scene_idx: int) -> str:
    """Render optional local MP4 clip & dissect contact sheet previews if files exist."""
    blocks: list[str] = []
    candidates = [
        folder / ep_name / f"scene{scene_idx + 1}.mp4",
        folder / ep_name / f"scene_{scene_idx + 1}.mp4",
        folder / ep_name / f"s{scene_idx + 1}.mp4",
        folder / f"{ep_name}_scene{scene_idx + 1}.mp4",
    ]
    for vid in candidates:
        if vid.exists():
            rel = vid.relative_to(folder).as_posix()
            blocks.append(
                f"<div class='media-preview'><div class='media-lbl'>Pratinjau Klip: <code>{html.escape(rel)}</code></div>"
                f"<video src='{html.escape(rel)}' controls preload='metadata' style='max-height:240px;border-radius:6px;border:1px solid var(--border);'></video></div>"
            )
            break

    dissect_dir = folder / ep_name / "dissect"
    if dissect_dir.is_dir():
        sheets = sorted(dissect_dir.glob("kontak_*.png"))
        if sheets:
            thumbs = "".join(
                f"<img src='{html.escape(s.relative_to(folder).as_posix())}' alt='{html.escape(s.name)}' "
                f"style='max-height:140px;border-radius:6px;border:1px solid var(--border);margin-right:8px;'>"
                for s in sheets[:4]
            )
            blocks.append(
                f"<div class='media-preview'><div class='media-lbl'>Contact Sheet Dissect ({len(sheets)}):</div><div>{thumbs}</div></div>"
            )
    return "".join(blocks)


def build_board_html(
    folder: pathlib.Path,
    verifier_module: Any,
    symptoms: list[dict[str, str]],
) -> str:
    """Build standalone HTML Production Studio (board.html v4.1)."""
    cfg = load_project_config(folder)
    max_wps = float(cfg.get("max_wps", MAX_WPS))
    default_target = str(cfg.get("target_model", "generic")).lower()
    if default_target not in EXPORT_TARGETS:
        default_target = "generic"

    report = verifier_module.run_checks(folder, strict=False)
    policy_report = audit_project_flow_policy(folder, target_model=default_target)
    historical_mode = bool(policy_report.get("historical_mode", False))
    brief = parse_brief(folder)
    konsep = parse_konsep(folder)
    cast = baca_cast(folder)
    sets = baca_set(folder)
    f2t, t2f = collect_asset_maps(folder)
    ratio = brief.get("Rasio", "")
    episodes = [
        parse_episode_scenes(ep, file_to_token=f2t, token_to_file=t2f)
        for ep in iter_episode_dirs(folder)
    ]

    badge_cls = "badge-ok" if report["status"] == "ok" else "badge-err"
    badge_txt = (
        f"32-Point Verifier: LOLOS ({len(episodes)} Ep · {len(cast)} Cast · {len(sets)} Set/Prop)"
        if report["status"] == "ok"
        else f"32-Point Verifier: {len(report['errors'])} Masalah"
    )
    policy_cls = "badge-ok" if policy_report["flow_safe"] else "badge-err"
    policy_txt = (
        "Flow Policy: AMAN"
        if policy_report["flow_safe"]
        else f"Flow Policy: {policy_report['violation_count']} Pelanggaran"
    )
    hist_pill = "<span class='hist-badge'>Mode Sejarah Aman</span>" if historical_mode else ""

    issues_html = ""
    if report["errors"] or report["warnings"]:
        items = "".join(f"<li class='err-item'>{html.escape(e)}</li>" for e in report["errors"])
        items += "".join(f"<li class='warn-item'>{html.escape(w)}</li>" for w in report["warnings"])
        issues_html = f"<section class='card' id='verifier-issues'><h2>Temuan Verifier</h2><ul class='issue-list'>{items}</ul></section>"

    cast_cards = []
    for tok, c in cast.items():
        voice_html = (
            f"<div class='voice-pill'>VOICE: {html.escape(c['voice'])}</div>"
            if c.get("voice")
            else ""
        )
        cast_cards.append(
            f"<div class='bible-card'>"
            f"<div class='bible-head'><strong>{html.escape(c['nama'])}</strong><code>[{html.escape(tok)}]</code></div>"
            f"<div class='file-pill'>{html.escape(c['berkas'] or '')}</div>"
            f"{voice_html}"
            f"<pre class='mono-sm'>{html.escape(c['panjang'].strip())}</pre>"
            f"</div>"
        )
    set_cards = []
    for name, s in sets.items():
        tok_badge = f"<code>[{html.escape(s['token'])}]</code>" if s["token"] else "<span class='tag-muted'>teks-saja</span>"
        file_badge = f"<div class='file-pill'>{html.escape(s['berkas'])}</div>" if s["berkas"] else ""
        set_cards.append(
            f"<div class='bible-card'>"
            f"<div class='bible-head'><strong>{html.escape(name)}</strong>{tok_badge}</div>"
            f"{file_badge}"
            f"<pre class='mono-sm'>{html.escape(s['blok'].strip())}</pre>"
            f"</div>"
        )

    scene_adapters_map: dict[str, dict[str, str]] = {}
    ep_sections = []
    for idx, ep in enumerate(episodes):
        reuse_banner = f"<p class='reuse-note'>{html.escape(ep['reuse'])}</p>" if ep["reuse"] else ""
        asset_blocks = []
        for aidx, a in enumerate(ep["assets"]):
            pid = f"aset-{ep['name']}-{a['token'] or aidx}"
            pos_btn = ""
            pos_pre = ""
            neg_btn = ""
            neg_pre = ""
            if a.get("positive_prompt") and a.get("negative_prompt"):
                ppid = f"{pid}-pos"
                pos_btn = f"<button class='copy-btn' onclick=\"copyPrompt('{ppid}', this)\">Salin Positive-Only</button>"
                pos_pre = f"<pre id='{ppid}' class='prompt-pre prompt-hidden'>{html.escape(a['positive_prompt'])}</pre>"
            if a.get("negative_prompt"):
                npid = f"{pid}-neg"
                neg_btn = f"<button class='copy-btn' onclick=\"copyPrompt('{npid}', this)\">Salin Negative (Avoid)</button>"
                neg_pre = f"<pre id='{npid}' class='prompt-pre prompt-hidden'>{html.escape(a['negative_prompt'])}</pre>"

            preview_html = ""
            fname = a.get("file", "")
            if fname:
                for cand in (folder / fname, folder / "assets" / fname, folder / ep["name"] / fname):
                    if cand.exists():
                        rel_src = cand.relative_to(folder).as_posix()
                        preview_html = f"<div style='margin:8px 0;'><img src='{html.escape(rel_src)}' alt='{html.escape(fname)}' style='max-height:180px;border-radius:8px;border:1px solid var(--border);'></div>"
                        break
            chk_key = f"chk-{folder.name}-{pid}"
            asset_blocks.append(
                f"<div class='prompt-box'>"
                f"<div class='prompt-top'><div><strong>{html.escape(a['title'])}</strong> · <span class='file-pill'>{html.escape(fname)}</span>"
                f" <select class='status-sel' data-key='{html.escape(chk_key)}' onchange=\"saveStatus(this)\">"
                f"<option value='todo'>Belum</option><option value='gen'>Generate</option><option value='rev'>Revisi</option><option value='done'>Final</option></select></div>"
                f"<div class='btn-group'>{pos_btn}{neg_btn}<button class='copy-btn' onclick=\"copyPrompt('{pid}', this)\">Salin Prompt Aset</button></div></div>"
                f"{preview_html}"
                f"<pre id='{pid}' class='prompt-pre'>{html.escape(a['prompt'])}</pre>"
                f"{pos_pre}{neg_pre}"
                f"</div>"
            )

        scene_blocks = []
        ep_shot_offset = 0
        for sidx, sc in enumerate(ep["scenes"]):
            spid = f"vid-{ep['name']}-{sidx}"
            seid = f"{spid}-el"
            # Precompute target-adapted prompt variants for client-side Target Switcher
            variants: dict[str, str] = {}
            for tgt in EXPORT_TARGETS:
                adapted = adapt_scene_for_target(
                    sc,
                    target=tgt,
                    ratio=ratio,
                    historical_mode=historical_mode,
                    cfg=cfg,
                )
                variants[tgt] = adapted.get("prompt") or adapted.get("positive_prompt") or sc["prompt"]
            scene_adapters_map[spid] = variants

            slots = sc.get("element_slots") or []
            if slots:
                slot_pills = []
                for sl in slots:
                    tok_part = f" [{sl['token']}]" if sl.get("token") else ""
                    lbl = f"#{sl['slot']} {sl['file']}{tok_part} ({sl['element']} / @Image{sl['slot']})"
                    slot_pills.append(f"<span class='file-pill'>{html.escape(lbl)}</span>")
                att_html = "".join(slot_pills)
            else:
                att_html = "".join(f"<span class='file-pill'>{html.escape(fn)}</span>" for fn in sc["attachments"])

            total_dur = max(1, sc["dur"])
            timeline_segs = []
            for sb in sc["shot_bars"]:
                pct = (sb["dur"] / total_dur) * 100.0
                global_shot_num = ep_shot_offset + sb["n"]
                sid = f"s{global_shot_num:02d}"
                risk_txt = ep["risks"].get(sid, "")
                risk_cls = " seg-risk" if risk_txt else ""
                wps_str = f" · {sb['wps']:.2f} k/d" if sb.get("words") else ""
                title_tip = f"SHOT {sb['n']} ({sid}, {sb['start']}-{sb['end']}s{wps_str}) {sb['meta']}"
                if risk_txt:
                    title_tip += f" | RISIKO: {risk_txt}"
                timeline_segs.append(
                    f"<div class='tl-seg{risk_cls}' style='width:{pct:.2f}%' title='{html.escape(title_tip)}'>"
                    f"<span class='tl-id'>S{sb['n']}</span><span class='tl-sec'>{sb['dur']}s</span>"
                    f"</div>"
                )
            ep_shot_offset += len(sc["shot_bars"])
            schk_key = f"chk-{folder.name}-{spid}"
            media_preview = _find_local_media_preview(folder, ep["name"], sidx)
            initial_prompt = variants.get(default_target, sc["prompt"])
            scene_blocks.append(
                f"<div class='prompt-box'>"
                f"<div class='prompt-top'>"
                f"<div><strong>{html.escape(sc['title'])}</strong>"
                f" <select class='status-sel' data-key='{html.escape(schk_key)}' onchange=\"saveStatus(this)\">"
                f"<option value='todo'>Belum</option><option value='gen'>Generate</option><option value='rev'>Revisi</option><option value='done'>Final</option></select>"
                f"<div class='att-row'>Slot Lampiran: {att_html}</div></div>"
                f"<div class='btn-group'>"
                f"<button class='copy-btn' onclick=\"copyPrompt('{seid}', this)\">Salin Mode @Element</button>"
                f"<button class='copy-btn copy-primary' onclick=\"copyPrompt('{spid}', this)\">Salin Prompt Aktif</button>"
                f"</div>"
                f"</div>"
                f"<div class='tl-bar'>{''.join(timeline_segs)}</div>"
                f"{media_preview}"
                f"<pre id='{spid}' class='prompt-pre' data-scene-id='{spid}'>{html.escape(initial_prompt)}</pre>"
                f"<pre id='{seid}' class='prompt-pre prompt-hidden'>{html.escape(sc.get('prompt_element_mode', sc['prompt']))}</pre>"
                f"</div>"
            )

        shot_rows_html = []
        for sh in ep["shots"]:
            risk_badge = (
                f"<span class='risk-pill' title='{html.escape(ep['risks'][sh['id']])}'>RISIKO</span>"
                if sh["id"] in ep["risks"]
                else "<span class='ok-pill'>AMAN</span>"
            )
            wps_val = sh.get("wps", 0.0)
            words_val = sh.get("words", 0)
            if words_val > 0:
                wps_cls = "num wps-warn" if wps_val > max_wps else "num"
                wps_cell = f"<span title='{words_val} kata / {sh['dur']}d (batas {max_wps})'>{wps_val:.2f} k/d</span>"
            else:
                wps_cls = "num muted"
                wps_cell = "—"
            shot_rows_html.append(
                f"<tr><td class='num'>{html.escape(sh['id'])}</td><td class='num'>{sh['dur']}s</td>"
                f"<td class='{wps_cls}'>{wps_cell}</td>"
                f"<td>{html.escape(sh['set'])}</td><td>{html.escape(sh['size'])}</td>"
                f"<td>{html.escape(sh['cam'])}</td><td>{html.escape(sh['dlg'])}</td><td>{risk_badge}</td></tr>"
            )

        active_cls = " active" if idx == 0 else ""
        ep_sections.append(
            f"<div id='tab-{html.escape(ep['name'])}' class='ep-panel{active_cls}'>"
            f"<h2>{html.escape(ep['title'])}</h2>"
            f"<h3>Shot List & Audit Risiko</h3>"
            f"<div class='table-wrap'><table><thead><tr><th>Shot</th><th>Durasi</th><th>WPS</th><th>Set</th><th>Ukuran</th><th>Posisi Kamera</th><th>Dialog</th><th>Status</th></tr></thead>"
            f"<tbody>{''.join(shot_rows_html)}</tbody></table></div>"
            f"<h3>Prompt Aset (Gerbang 5)</h3>{reuse_banner}{''.join(asset_blocks) if asset_blocks else '<p class=muted>Semua aset memakai ulang dari episode sebelumnya.</p>'}"
            f"<h3>Prompt Video (Gerbang 6)</h3>{''.join(scene_blocks)}"
            f"</div>"
        )

    ep_tabs = "".join(
        f"<button class='tab-btn{' active' if i == 0 else ''}' onclick=\"showTab('{html.escape(ep['name'])}', this)\">{html.escape(ep['name'].upper())}</button>"
        for i, ep in enumerate(episodes)
    )
    target_opts = "".join(
        f"<option value='{t}'{' selected' if t == default_target else ''}>{t.upper()}</option>"
        for t in EXPORT_TARGETS
    )
    symptoms_json = json.dumps(symptoms, ensure_ascii=False).replace("</", "<\\/")
    adapters_json = json.dumps(scene_adapters_map, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Microdrama Studio v4.1 — {html.escape(brief.get('Title', 'Proyek'))}</title>
<style>
  :root {{
    --bg: #0c0f14; --surface: #141922; --surface-2: #1b222e; --border: #262e3d;
    --text: #eef2f7; --muted: #93a0b4; --accent: #f59e0b; --ok: #10b981; --err: #ef4444;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); line-height: 1.5; }}
  .wrap {{ max-width: 1220px; margin: 0 auto; padding: 24px 20px 64px; }}
  .topbar {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 16px; border-bottom: 1px solid var(--border); padding-bottom: 18px; margin-bottom: 18px; }}
  h1 {{ margin: 0; font-size: 22px; font-weight: 700; letter-spacing: -0.02em; }}
  h2 {{ font-size: 17px; margin: 0 0 12px; font-weight: 600; }}
  h3 {{ font-size: 14px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); margin: 24px 0 10px; }}
  .sub {{ color: var(--muted); font-size: 13px; margin-top: 4px; }}
  .studio-bar {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 10px 14px; margin-bottom: 20px; }}
  .studio-bar-left, .studio-bar-right {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }}
  .live-only {{ display: none; }}
  .live-badge {{ font-size: 11px; font-weight: 700; color: #34d399; background: rgba(16,185,129,0.12); border: 1px solid rgba(16,185,129,0.35); padding: 3px 8px; border-radius: 4px; }}
  .toast {{ font-size: 12px; color: var(--accent); margin-left: 6px; }}
  .badge-ok {{ background: rgba(16,185,129,0.12); color: #34d399; border: 1px solid rgba(16,185,129,0.35); padding: 6px 12px; border-radius: 6px; font-size: 12px; font-weight: 600; font-variant-numeric: tabular-nums; }}
  .badge-err {{ background: rgba(239,68,68,0.12); color: #f87171; border: 1px solid rgba(239,68,68,0.35); padding: 6px 12px; border-radius: 6px; font-size: 12px; font-weight: 600; }}
  .hist-badge {{ font-size: 11px; font-weight: 600; color: #93c5fd; background: rgba(59,130,246,0.12); border: 1px solid rgba(59,130,246,0.35); padding: 4px 9px; border-radius: 5px; }}
  .grid-meta {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin-bottom: 20px; }}
  .meta-box {{ background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 12px 14px; }}
  .meta-k {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }}
  .meta-v {{ font-size: 14px; font-weight: 600; margin-top: 4px; font-variant-numeric: tabular-nums; }}
  .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 18px; margin-bottom: 20px; }}
  .bible-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 14px; }}
  .bible-card {{ background: var(--surface-2); border: 1px solid var(--border); border-radius: 8px; padding: 14px; }}
  .bible-head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }}
  code {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; color: var(--accent); }}
  .file-pill {{ display: inline-block; font-family: ui-monospace, monospace; font-size: 11px; background: #0d121a; border: 1px solid var(--border); color: #cbd5e1; padding: 2px 7px; border-radius: 4px; margin: 2px 4px 2px 0; }}
  .voice-pill {{ display: block; font-size: 11.5px; color: #93c5fd; background: rgba(59,130,246,0.1); border: 1px solid rgba(59,130,246,0.28); padding: 4px 8px; border-radius: 4px; margin: 6px 0; }}
  .mono-sm {{ font-family: ui-monospace, monospace; font-size: 11.5px; color: #cbd5e1; white-space: pre-wrap; margin: 8px 0 0; line-height: 1.45; }}
  .tabs {{ display: flex; gap: 8px; border-bottom: 1px solid var(--border); padding-bottom: 10px; margin-bottom: 20px; }}
  .tab-btn {{ background: var(--surface); border: 1px solid var(--border); color: var(--muted); padding: 7px 14px; border-radius: 6px; cursor: pointer; font-size: 13px; font-weight: 600; }}
  .tab-btn.active {{ background: var(--surface-2); color: var(--text); border-color: var(--accent); }}
  .ep-panel {{ display: none; }}
  .ep-panel.active {{ display: block; }}
  .table-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 8px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; background: var(--surface); }}
  th, td {{ text-align: left; padding: 9px 12px; border-bottom: 1px solid var(--border); }}
  th {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); background: var(--surface-2); }}
  td.num {{ font-variant-numeric: tabular-nums; font-family: ui-monospace, monospace; white-space: nowrap; }}
  td.wps-warn {{ color: #fbbf24; font-weight: 700; }}
  .risk-pill {{ background: rgba(245,158,11,0.14); color: #fbbf24; border: 1px solid rgba(245,158,11,0.35); padding: 2px 7px; border-radius: 4px; font-size: 11px; font-weight: 600; }}
  .ok-pill {{ background: rgba(16,185,129,0.12); color: #34d399; border: 1px solid rgba(16,185,129,0.28); padding: 2px 7px; border-radius: 4px; font-size: 11px; font-weight: 600; }}
  .prompt-box {{ background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 14px; margin-bottom: 16px; }}
  .prompt-top {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: 10px; margin-bottom: 10px; }}
  .att-row {{ margin-top: 4px; font-size: 12px; color: var(--muted); }}
  .btn-group {{ display: flex; flex-wrap: wrap; gap: 8px; }}
  .copy-btn {{ background: var(--surface-2); border: 1px solid var(--border); color: var(--text); padding: 7px 13px; border-radius: 6px; cursor: pointer; font-size: 12px; font-weight: 600; }}
  .copy-btn:hover {{ border-color: var(--accent); }}
  .copy-primary {{ background: #f59e0b; color: #0c0f14; border-color: #f59e0b; }}
  .status-sel {{ background: var(--surface-2); color: var(--text); border: 1px solid var(--border); border-radius: 5px; padding: 4px 8px; font-size: 11.5px; margin-left: 6px; cursor: pointer; }}
  .tl-bar {{ display: flex; gap: 3px; margin-bottom: 10px; height: 28px; }}
  .tl-seg {{ background: var(--surface-2); border: 1px solid var(--border); border-radius: 4px; display: flex; align-items: center; justify-content: space-between; padding: 0 7px; font-size: 11px; font-family: ui-monospace, monospace; font-variant-numeric: tabular-nums; overflow: hidden; }}
  .tl-seg.seg-risk {{ border-color: rgba(245,158,11,0.65); background: rgba(245,158,11,0.08); }}
  .tl-sec {{ color: var(--muted); }}
  .media-preview {{ margin: 10px 0; }}
  .media-lbl {{ font-size: 12px; color: var(--muted); margin-bottom: 6px; }}
  .prompt-pre {{ background: #0a0d12; border: 1px solid var(--border); border-radius: 6px; padding: 12px; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; color: #dbe3ee; white-space: pre-wrap; max-height: 360px; overflow-y: auto; margin: 0; }}
  .prompt-hidden {{ display: none; }}
  .reuse-note {{ font-size: 13px; color: var(--accent); margin: 4px 0 12px; }}
  .muted {{ color: var(--muted); font-size: 13px; }}
  .issue-list {{ margin: 0; padding-left: 18px; font-size: 13px; }}
  .err-item {{ color: #f87171; margin-bottom: 4px; }}
  .warn-item {{ color: #fbbf24; margin-bottom: 4px; }}
  .sym-input {{ width: 100%; background: #0a0d12; border: 1px solid var(--border); color: var(--text); padding: 10px 12px; border-radius: 6px; font-size: 13px; outline: none; }}
  .sym-input:focus {{ border-color: var(--accent); }}
  .sym-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 12px; }}
  .sym-card {{ background: var(--surface-2); border: 1px solid var(--border); border-radius: 6px; padding: 12px 14px; font-size: 12.5px; }}
  .sym-id {{ font-family: ui-monospace, monospace; color: var(--accent); font-weight: 700; margin-right: 6px; }}
  .sym-fix {{ margin-top: 6px; color: #34d399; }}
</style>
</head>
<body>
<div class="wrap">
  <header class="topbar">
    <div>
      <h1>Microdrama Studio v4.1 · {html.escape(brief.get('Title', 'Proyek'))}</h1>
      <div class="sub">{html.escape(brief.get('Topik', ''))}</div>
    </div>
    <div id="verifier-badge" class="{badge_cls}">{html.escape(badge_txt)}</div>
  </header>

  <section class="studio-bar">
    <div class="studio-bar-left">
      <label for="target-model-sel" class="muted">Adaptor Model:</label>
      <select id="target-model-sel" class="status-sel" onchange="switchTargetModel(this.value)">{target_opts}</select>
      <span id="policy-badge" class="{policy_cls}">{html.escape(policy_txt)}</span>
      {hist_pill}
      <span id="live-indicator" class="live-badge live-only">LIVE STUDIO</span>
      <span id="live-toast" class="toast"></span>
    </div>
    <div class="studio-bar-right live-only" id="live-actions">
      <button class="copy-btn" onclick="liveAction('/api/sync', 'POST', 'Bible disinkronkan!')">Sync Bible</button>
      <button class="copy-btn" onclick="liveCheck()">Re-Check 32-Poin</button>
      <button class="copy-btn" onclick="liveRebuild()">Rebuild Board</button>
      <button class="copy-btn" onclick="downloadLiveExport()">Unduh Export JSON</button>
    </div>
  </section>

  <section class="grid-meta">
    <div class="meta-box"><div class="meta-k">Format</div><div class="meta-v">{html.escape(brief.get('Format', '—'))}</div></div>
    <div class="meta-box"><div class="meta-k">Rasio (UI AI Video)</div><div class="meta-v">{html.escape(brief.get('Rasio', '—'))}</div></div>
    <div class="meta-box"><div class="meta-k">Durasi Target</div><div class="meta-v">{html.escape(brief.get('Durasi', '—'))}</div></div>
    <div class="meta-box"><div class="meta-k">Bahasa Dialog</div><div class="meta-v">{html.escape(brief.get('Bahasa dialog', '—'))}</div></div>
    <div class="meta-box"><div class="meta-k">Look</div><div class="meta-v">{html.escape(brief.get('Look', '—'))}</div></div>
  </section>

  {issues_html}

  <section class="card">
    <h2>Konsep & Rubrik</h2>
    <p><strong>Logline:</strong> {html.escape(konsep['logline'])}</p>
    <p><strong>Hook Dipilih:</strong> {html.escape(konsep['hook'])}</p>
    <p><strong>Rubrik:</strong> <code>{html.escape(konsep['rubrik'])}</code></p>
  </section>

  <section class="card">
    <h2>Cast & Set Bible Terkunci</h2>
    <div class="bible-grid">{''.join(cast_cards + set_cards)}</div>
  </section>

  <nav class="tabs">{ep_tabs}</nav>
  {''.join(ep_sections)}

  <section class="card" id="symptom-finder" style="margin-top:28px;">
    <h2>Diagnosa Cepat {len(symptoms)} Gejala Plot Hole & Kebijakan</h2>
    <p class="muted">Cari gejala klip AI pasca-generate dari basis aturan <code>dissect_video.py</code> (contoh: <code>pintu</code>, <code>tokoh berpengaruh</code>, <code>sejarah</code>, <code>lip sync</code>, <code>dua plate</code>).</p>
    <input id="sym-search" type="search" class="sym-input" placeholder="Ketik kata kunci gejala atau tag perbaikan..." oninput="filterSymptoms()">
    <div id="sym-count" class="muted" style="margin:8px 0 12px;"></div>
    <div id="sym-list" class="sym-grid"></div>
  </section>
</div>
<script>
const SYMPTOMS = {symptoms_json};
const SCENE_ADAPTERS = {adapters_json};
const IS_LIVE = location.protocol === 'http:' || location.protocol === 'https:';

function escHtml(s) {{
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}}
function showToast(msg) {{
  const el = document.getElementById('live-toast');
  if (!el) return;
  el.textContent = msg;
  setTimeout(() => {{ if (el.textContent === msg) el.textContent = ''; }}, 2600);
}}
function switchTargetModel(target) {{
  Object.keys(SCENE_ADAPTERS).forEach(spid => {{
    const pre = document.getElementById(spid);
    if (pre && SCENE_ADAPTERS[spid][target]) {{
      pre.textContent = SCENE_ADAPTERS[spid][target];
    }}
  }});
  showToast('Mode adaptor: ' + target.toUpperCase());
}}
async function liveAction(url, method, okMsg) {{
  try {{
    const res = await fetch(url, {{ method }});
    const data = await res.json();
    showToast(data.ok ? okMsg : ('Gagal: ' + (data.error || res.status)));
  }} catch (e) {{
    showToast('Error jaringan: ' + e.message);
  }}
}}
async function liveCheck() {{
  try {{
    const res = await fetch('/api/check');
    const data = await res.json();
    const badge = document.getElementById('verifier-badge');
    if (badge) {{
      const ok = data.status === 'ok';
      badge.className = ok ? 'badge-ok' : 'badge-err';
      badge.textContent = ok
        ? '32-Point Verifier: LOLOS (' + (data.warnings ? data.warnings.length : 0) + ' warning)'
        : '32-Point Verifier: ' + (data.errors ? data.errors.length : 0) + ' Masalah';
    }}
    showToast(data.status === 'ok' ? 'Semua 32 cek lolos!' : 'Ditemukan ' + data.errors.length + ' masalah');
  }} catch (e) {{
    showToast('Gagal menjalankan check: ' + e.message);
  }}
}}
async function liveRebuild() {{
  await liveAction('/api/rebuild', 'POST', 'Board dibangun ulang, memuat...');
  setTimeout(() => location.reload(), 450);
}}
function downloadLiveExport() {{
  const sel = document.getElementById('target-model-sel');
  const tgt = sel ? sel.value : 'generic';
  window.open('/api/export?target=' + encodeURIComponent(tgt), '_blank');
}}
function filterSymptoms() {{
  const qEl = document.getElementById('sym-search');
  const listEl = document.getElementById('sym-list');
  const countEl = document.getElementById('sym-count');
  if (!listEl || !countEl) return;
  const q = (qEl ? qEl.value : '').trim().toLowerCase();
  const terms = q.split(/\\s+/).filter(Boolean);
  const matches = SYMPTOMS.filter(item => {{
    if (!terms.length) return true;
    const hay = (item.gejala + ' ' + item.penyebab + ' ' + item.perbaikan + ' ' + (item.tags || '')).toLowerCase();
    return terms.every(t => hay.includes(t));
  }});
  countEl.textContent = matches.length + ' dari ' + SYMPTOMS.length + ' gejala ditampilkan';
  listEl.innerHTML = matches.map(item =>
    `<div class="sym-card">` +
      `<div><span class="sym-id">[#${{escHtml(item.id.padStart(2, '0'))}}]</span><strong>${{escHtml(item.gejala)}}</strong></div>` +
      `<div class="muted" style="margin-top:4px;">Penyebab: ${{escHtml(item.penyebab)}}</div>` +
      `<div class="sym-fix">Perbaikan: ${{escHtml(item.perbaikan)}}</div>` +
    `</div>`
  ).join('');
}}
function showTab(ep, btn) {{
  document.querySelectorAll('.ep-panel').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
  const target = document.getElementById('tab-' + ep);
  if (target) target.classList.add('active');
  if (btn) btn.classList.add('active');
}}
function _fallbackCopy(text) {{
  const ta = document.createElement('textarea');
  ta.value = text;
  ta.style.position = 'fixed';
  ta.style.left = '-9999px';
  document.body.appendChild(ta);
  ta.select();
  try {{ document.execCommand('copy'); }} finally {{ document.body.removeChild(ta); }}
}}
function copyPrompt(id, btn) {{
  const el = document.getElementById(id);
  const text = el ? el.textContent : '';
  const markCopied = () => {{
    const prev = btn.textContent;
    btn.textContent = 'Tersalin!';
    setTimeout(() => btn.textContent = prev, 1400);
  }};
  if (navigator.clipboard && navigator.clipboard.writeText) {{
    navigator.clipboard.writeText(text).then(markCopied).catch(() => {{ _fallbackCopy(text); markCopied(); }});
  }} else {{
    _fallbackCopy(text);
    markCopied();
  }}
}}
function saveStatus(sel) {{
  const k = sel.dataset.key;
  const v = sel.value;
  try {{ localStorage.setItem(k, v); }} catch (_e) {{}}
  if (IS_LIVE) {{
    fetch('/api/state', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ key: k, value: v }})
    }}).catch(() => {{}});
  }}
}}
async function restoreStatuses() {{
  let remoteState = {{}};
  if (IS_LIVE) {{
    try {{
      const res = await fetch('/api/state');
      if (res.ok) remoteState = await res.json();
    }} catch (_e) {{}}
  }}
  document.querySelectorAll('.status-sel').forEach(sel => {{
    const k = sel.dataset.key;
    if (remoteState && remoteState[k]) {{
      sel.value = remoteState[k];
      return;
    }}
    try {{
      const saved = localStorage.getItem(k);
      if (saved) sel.value = saved;
    }} catch (_e) {{}}
  }});
}}
document.addEventListener('DOMContentLoaded', () => {{
  if (IS_LIVE) {{
    document.querySelectorAll('.live-only').forEach(el => el.style.display = 'inline-flex');
  }}
  filterSymptoms();
  restoreStatuses();
}});
</script>
</body>
</html>
"""
