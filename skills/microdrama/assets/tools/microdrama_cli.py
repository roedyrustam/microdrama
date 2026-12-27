#!/usr/bin/env python3
"""Microdrama v4.1 Production CLI: init, add-ep, status, sync, board, serve, export, export-srt, check, policy-check, dissect, doctor, sync-plugin.

Zero external dependencies (Python 3.10+ stdlib only).
Modularized via assets/tools/microdrama_pkg/ while preserving full backwards-compatible API.
"""
from __future__ import annotations

import argparse
import http.server
import json
import pathlib
import re
import shutil
import sys
from typing import Any

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import check_prompts as verifier  # noqa: E402
import dissect_video  # noqa: E402
import repo_topics  # noqa: E402
import topic_generator  # noqa: E402
from microdrama_pkg import (  # noqa: E402
    PLUGIN_VERSION,
    resolve_repo_root,
    resolve_template_dir,
)
from microdrama_pkg.exporters import (  # noqa: E402
    EXPORT_TARGETS,
    TIMING_FORMATS,
    adapt_scene_for_target as _adapt_scene_for_target,
    build_export_bundle as _build_export_bundle_impl,
    export_timings,
)
from microdrama_pkg.parser import (  # noqa: E402
    build_scene_elements as _build_scene_elements,
    collect_asset_maps as _collect_asset_maps,
    has_unfilled_placeholders as _has_unfilled_placeholders,
    iter_episode_dirs,
    parse_brief as _parse_brief,
    parse_episode_scenes as _parse_episode_scenes,
    parse_konsep as _parse_konsep,
    split_asset_prompt_and_avoid as _split_asset_prompt_and_avoid,
)
from microdrama_pkg.plugin_sync import (  # noqa: E402
    sync_plugin_bundles,
    sync_tree as _sync_tree,
)
from microdrama_pkg.policy_guard import audit_project_flow_policy  # noqa: E402
from microdrama_pkg.studio_html import build_board_html  # noqa: E402
from microdrama_pkg.studio_server import make_studio_handler  # noqa: E402
from microdrama_pkg.sync_engine import sync_project  # noqa: E402

TEMPLATE_DIR = resolve_template_dir()

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def build_export_bundle(folder: pathlib.Path, target: str = "generic") -> dict[str, Any]:
    """Backwards-compatible wrapper for multi-model JSON export."""
    return _build_export_bundle_impl(folder, verifier, target=target)


def cmd_init(args: argparse.Namespace) -> int:
    target = pathlib.Path(args.folder)
    if (target / "brief.md").exists() and not args.force:
        print(f"Proyek sudah ada di {target}. Gunakan --force untuk menimpa.", file=sys.stderr)
        return 1

    tpl_dir = resolve_template_dir()
    target.mkdir(parents=True, exist_ok=True)
    ep01 = target / "ep01"
    ep01.mkdir(parents=True, exist_ok=True)
    title = args.title or target.name.replace("-", " ").replace("_", " ").title()

    topic_data = None
    if getattr(args, "genre", None):
        try:
            topic_data = topic_generator.generate_topics(
                genre=args.genre,
                count=1,
                seed=getattr(args, "seed", None),
            )[0]
            if not args.title:
                title = topic_data["title"]
        except Exception as exc:
            print(f"[WARN] Gagal membuat topic otomatis untuk genre '{args.genre}': {exc}", file=sys.stderr)

    root_files = ["brief.md", "konsep.md", "cast.md", "set.md"]
    ep_files = ["naskah.md", "prompt-aset.md", "prompt-video.md"]

    for fname in root_files:
        content = (tpl_dir / fname).read_text(encoding="utf-8")
        content = content.replace("<judul proyek>", title).replace("<judul>", title)
        if topic_data:
            if fname == "brief.md":
                content = content.replace("<Microdrama seri / Short movie / Scene tunggal>", "Microdrama seri")
                content = content.replace("<diisi user>", "9:16", 1)
                content = content.replace("<diisi user, dalam detik>", "30 detik")
                content = content.replace("<diisi user; kosongkan kalau bukan seri>", "3")
                content = content.replace("<diisi user>", "Indonesia", 1)
                content = content.replace("<diisi user>", "Live-action sinematik", 1)
                content = content.replace("<kalimat asli user, apa adanya, jangan diparafrase>", topic_data["logline"])
            elif fname == "konsep.md":
                content = content.replace(
                    "<satu kalimat: tokoh dengan satu sifat konkret — kejadian — pembalik yang penonton tahu tapi\ntokoh lain belum>",
                    topic_data["logline"],
                )
                content = content.replace("<satu kalimat>", topic_data["premise_lines"][0].replace("Premis: ", ""))
                content = content.replace("<satu hal janggal yang belum dijelaskan>", topic_data["premise_lines"][1].replace("Pemicu: ", ""))
                content = content.replace("<satu hal yang tokoh utama selalu atau tidak pernah lakukan>", topic_data["premise_lines"][2].replace("Krisis: ", ""))
                hook_txt = (
                    f"1. **Audio Hook** — {topic_data['hook_audio']}\n"
                    f"2. **Visual Hook** — {topic_data['hook_visual']}\n"
                    "3. **Pacing Hook** — 30 detik intensif split 4-30s"
                )
                content = re.sub(r"1\. \*\*<nama rumus>\*\*.*\n2\. \*\*<nama rumus>\*\*.*\n3\. \*\*<nama rumus>\*\*.*", lambda _m: hook_txt, content)
                content = content.replace("<diisi setelah user menjawab>", "1 (Audio Hook)")
                rub = topic_data["rubric"]
                avg_str = f"{topic_generator.compute_rubric_average(rub):.1f}".replace(".", ",")
                content = content.replace(
                    "Hook <n> · Spesifik <n> · Detail meleset <n> · Dialog <n> · Diam <n> · Tanam & bayar <n> ·\nAkhir <n> — rata-rata <n,n> · Konsisten Ya · Tanpa teks Ya",
                    f"Hook {rub['hook']} · Spesifik {rub['spesifik']} · Detail meleset {rub['detail_meleset']} · Dialog {rub['dialog']} · Diam {rub['diam']} · Tanam & bayar {rub['tanam_bayar']} · Akhir {rub['akhir']} — rata-rata {avg_str} · Konsisten Ya · Tanpa teks Ya",
                )
            elif fname == "cast.md":
                content = content.replace("<nama tokoh>", topic_data["char_protagonist"].split(",")[0], 1)
            elif fname == "set.md":
                content = content.replace("<nama set>", topic_data["sets"][0].split(" yang ")[0], 1)
        (target / fname).write_text(content, encoding="utf-8")

    for fname in ep_files:
        content = (tpl_dir / fname).read_text(encoding="utf-8")
        content = content.replace("<judul>", title).replace("<judul episode>", "Episode 1").replace("<NN>", "01")
        if fname == "prompt-aset.md":
            content = re.sub(r"^Pakai ulang dari ep <NN>.*\n\n", "", content, flags=re.M)
        (ep01 / fname).write_text(content, encoding="utf-8")

    print(f"Proyek Microdrama diinisialisasi di: {target}")
    if topic_data:
        print(f"Topik otomatis diterapkan: {topic_data['title']} ({topic_data['id']}) — Genre: {args.genre}")
        print("Langkah berikutnya: periksa cast.md & set.md lalu jalankan 'microdrama_cli.py sync'.")
    else:
        print("Langkah berikutnya: isi brief.md (Gerbang 1) lalu konsep.md (Gerbang 2).")
    return 0


def cmd_add_ep(args: argparse.Namespace) -> int:
    target = pathlib.Path(args.folder)
    if not (target / "brief.md").exists():
        print(f"Folder bukan proyek Microdrama yang valid (brief.md tidak ditemukan): {target}", file=sys.stderr)
        return 1

    ep_num = int(args.ep_num)
    if ep_num < 1:
        print("Nomor episode harus >= 1.", file=sys.stderr)
        return 1
    nn = f"{ep_num:02d}"
    ep_dir = target / f"ep{nn}"
    if ep_dir.exists() and not args.force:
        print(f"Episode ep{nn} sudah ada di {target}. Gunakan --force untuk menimpa.", file=sys.stderr)
        return 1
    ep_dir.mkdir(parents=True, exist_ok=True)

    tpl_dir = resolve_template_dir()
    brief_text = (target / "brief.md").read_text(encoding="utf-8")
    m_title = re.search(r"^# Brief — (.+)$", brief_text, re.M)
    proj_title = m_title.group(1).strip() if m_title else target.name
    ep_title = args.title or f"Episode {ep_num}"

    prior_assets: list[str] = []
    for prev_ep in [p for p in iter_episode_dirs(target) if int(p.name[2:]) < ep_num]:
        aset_file = prev_ep / "prompt-aset.md"
        if aset_file.exists():
            for match in re.findall(r"Simpan sebagai: `([^`]+)`", aset_file.read_text(encoding="utf-8")):
                if match not in prior_assets and "<" not in match:
                    prior_assets.append(match)

    for fname in ("naskah.md", "prompt-aset.md", "prompt-video.md"):
        content = (tpl_dir / fname).read_text(encoding="utf-8")
        content = (
            content.replace("<judul>", f"{proj_title} · Ep {nn}")
            .replace("<judul episode>", ep_title)
            .replace("<NN>", nn)
        )
        if fname == "prompt-aset.md":
            if prior_assets:
                reuse_line = "Pakai ulang dari ep sebelumnya, jangan generate ulang: " + ", ".join(
                    f"`{a}`" for a in prior_assets
                ) + "."
                content = re.sub(r"^Pakai ulang dari ep .*$", lambda _m: reuse_line, content, flags=re.M)
            else:
                content = re.sub(r"^Pakai ulang dari ep .*\n\n", "", content, flags=re.M)
        (ep_dir / fname).write_text(content, encoding="utf-8")

    print(f"Episode ep{nn} ditambahkan ke {target}.")
    if prior_assets:
        print("Aset yang otomatis masuk daftar pakai ulang:", ", ".join(prior_assets))
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    folder = pathlib.Path(args.folder)
    if not (folder / "cast.md").exists() or not (folder / "set.md").exists():
        print("cast.md atau set.md tidak ditemukan.", file=sys.stderr)
        return 1

    dry_run = bool(getattr(args, "dry_run", False))
    show_diff = bool(getattr(args, "diff", False))
    result = sync_project(folder, dry_run=dry_run)

    for ep_info in result["episodes"]:
        prefix = "[DRY-RUN] Akan disinkronkan" if dry_run else "Disinkronkan"
        print(f"{prefix} {ep_info['episode']}: {ep_info['assets_changed']} aset, {ep_info['scenes_changed']} scene/lampiran.")

    if (dry_run or show_diff) and result["diffs"]:
        for diff_text in result["diffs"].values():
            if diff_text:
                print(diff_text, end="")

    if result["total_changes"] == 0:
        print("Semua blok terkunci dan lampiran sudah 100% sinkron.")
    return 0


def inspect_project_status(folder: pathlib.Path, strict: bool = False) -> dict[str, Any]:
    """Inspect a Microdrama project folder across Gates 0-7 without altering files."""
    ep_dirs = iter_episode_dirs(folder)
    gates: list[dict[str, Any]] = []

    core_files = ["brief.md", "konsep.md", "cast.md", "set.md"]
    missing_core = [name for name in core_files if not (folder / name).exists()]
    if missing_core or not ep_dirs:
        missing_parts = [f for f in missing_core]
        if not ep_dirs:
            missing_parts.append("ep01/")
        gates.append({"gate": 0, "name": "Inisialisasi & Struktur Folder", "status": "ERROR", "detail": f"Komponen belum ada: {', '.join(missing_parts)}"})
    else:
        gates.append({"gate": 0, "name": "Inisialisasi & Struktur Folder", "status": "PASS", "detail": f"{len(ep_dirs)} folder episode ({', '.join(d.name for d in ep_dirs)})"})

    brief = _parse_brief(folder)
    brief_p = folder / "brief.md"
    if not brief_p.exists():
        gates.append({"gate": 1, "name": "Brief Produksi", "status": "ERROR", "detail": "brief.md tidak ditemukan"})
    else:
        btext = brief_p.read_text(encoding="utf-8")
        if _has_unfilled_placeholders(btext) or not brief.get("Topik") or not brief.get("Format"):
            gates.append({"gate": 1, "name": "Brief Produksi", "status": "PENDING", "detail": "brief.md masih berisi placeholder atau jawaban brief belum dikunci"})
        else:
            gates.append({"gate": 1, "name": "Brief Produksi", "status": "PASS", "detail": f"{brief.get('Format', '—')} · {brief.get('Rasio', '—')} · {brief.get('Durasi', '—')}"})

    konsep = _parse_konsep(folder)
    konsep_p = folder / "konsep.md"
    if not konsep_p.exists():
        gates.append({"gate": 2, "name": "Konsep & Rubrik (Persetujuan 1)", "status": "ERROR", "detail": "konsep.md tidak ditemukan"})
    else:
        ktext = konsep_p.read_text(encoding="utf-8")
        if _has_unfilled_placeholders(ktext) or not konsep.get("logline"):
            gates.append({"gate": 2, "name": "Konsep & Rubrik (Persetujuan 1)", "status": "PENDING", "detail": "konsep.md belum diisi lengkap atau masih berisi placeholder"})
        else:
            gates.append({"gate": 2, "name": "Konsep & Rubrik (Persetujuan 1)", "status": "PASS", "detail": f"Rubrik {konsep.get('rubrik') or 'terisi'} · {konsep.get('hook') or 'hook dikunci'}"})

    cast_p = folder / "cast.md"
    set_p = folder / "set.md"
    cast = verifier.baca_cast(folder) if cast_p.exists() else {}
    sets = verifier.baca_set(folder) if set_p.exists() else {}
    if not cast_p.exists() or not set_p.exists():
        gates.append({"gate": 3, "name": "Cast & Set Bible (Persetujuan 2)", "status": "ERROR", "detail": "cast.md atau set.md tidak ditemukan"})
    else:
        cast_txt = cast_p.read_text(encoding="utf-8")
        set_txt = set_p.read_text(encoding="utf-8")
        if _has_unfilled_placeholders(cast_txt, allow_scene_action=True) or _has_unfilled_placeholders(set_txt) or not cast or not sets:
            gates.append({"gate": 3, "name": "Cast & Set Bible (Persetujuan 2)", "status": "PENDING", "detail": "cast.md atau set.md masih berisi placeholder / belum dikunci"})
        else:
            gates.append({"gate": 3, "name": "Cast & Set Bible (Persetujuan 2)", "status": "PASS", "detail": f"{len(cast)} tokoh · {len(sets)} set/properti terkunci"})

    if not ep_dirs:
        gates.append({"gate": 4, "name": "Naskah & Shot List (Persetujuan 3)", "status": "ERROR", "detail": "Belum ada folder episode"})
    else:
        naskah_missing = [ep.name for ep in ep_dirs if not (ep / "naskah.md").exists()]
        naskah_pending: list[str] = []
        total_shots = 0
        for ep in ep_dirs:
            np = ep / "naskah.md"
            if not np.exists():
                continue
            ntext = np.read_text(encoding="utf-8")
            shots_found = re.findall(r"^\|\s*(s\d+)\s*\|", ntext, re.M)
            total_shots += len(shots_found)
            if _has_unfilled_placeholders(ntext) or not shots_found:
                naskah_pending.append(ep.name)
        if naskah_missing:
            gates.append({"gate": 4, "name": "Naskah & Shot List (Persetujuan 3)", "status": "ERROR", "detail": f"naskah.md hilang di: {', '.join(naskah_missing)}"})
        elif naskah_pending:
            gates.append({"gate": 4, "name": "Naskah & Shot List (Persetujuan 3)", "status": "PENDING", "detail": f"Belum final di: {', '.join(naskah_pending)}"})
        else:
            gates.append({"gate": 4, "name": "Naskah & Shot List (Persetujuan 3)", "status": "PASS", "detail": f"{len(ep_dirs)} episode · {total_shots} shot"})

    if not ep_dirs:
        gates.append({"gate": 5, "name": "Prompt Aset", "status": "ERROR", "detail": "Belum ada folder episode"})
    else:
        aset_missing = [ep.name for ep in ep_dirs if not (ep / "prompt-aset.md").exists()]
        aset_pending: list[str] = []
        total_assets = 0
        for ep in ep_dirs:
            ap = ep / "prompt-aset.md"
            if not ap.exists():
                continue
            atext = ap.read_text(encoding="utf-8")
            kode_blocks = verifier.blok_kode(atext)
            has_reuse = bool(re.search(r"^Pakai ulang", atext, re.M))
            total_assets += len(kode_blocks)
            if _has_unfilled_placeholders(atext) or (not kode_blocks and not has_reuse):
                aset_pending.append(ep.name)
        if aset_missing:
            gates.append({"gate": 5, "name": "Prompt Aset", "status": "ERROR", "detail": f"prompt-aset.md hilang di: {', '.join(aset_missing)}"})
        elif aset_pending:
            gates.append({"gate": 5, "name": "Prompt Aset", "status": "PENDING", "detail": f"Belum lengkap di: {', '.join(aset_pending)}"})
        else:
            gates.append({"gate": 5, "name": "Prompt Aset", "status": "PASS", "detail": f"{total_assets} prompt aset siap"})

    if not ep_dirs:
        gates.append({"gate": 6, "name": "Prompt Video (11 Blok)", "status": "ERROR", "detail": "Belum ada folder episode"})
    else:
        vid_missing = [ep.name for ep in ep_dirs if not (ep / "prompt-video.md").exists()]
        vid_pending: list[str] = []
        total_scenes = 0
        for ep in ep_dirs:
            vp = ep / "prompt-video.md"
            if not vp.exists():
                continue
            vtext = vp.read_text(encoding="utf-8")
            kode_blocks = verifier.blok_kode(vtext)
            total_scenes += len(kode_blocks)
            if _has_unfilled_placeholders(vtext) or not kode_blocks:
                vid_pending.append(ep.name)
        if vid_missing:
            gates.append({"gate": 6, "name": "Prompt Video (11 Blok)", "status": "ERROR", "detail": f"prompt-video.md hilang di: {', '.join(vid_missing)}"})
        elif vid_pending:
            gates.append({"gate": 6, "name": "Prompt Video (11 Blok)", "status": "PENDING", "detail": f"Belum lengkap di: {', '.join(vid_pending)}"})
        else:
            gates.append({"gate": 6, "name": "Prompt Video (11 Blok)", "status": "PASS", "detail": f"{total_scenes} klip scene prompt siap"})

    report = verifier.run_checks(folder, strict=bool(strict)) if (folder / "brief.md").exists() else {"status": "error", "errors": ["Proyek belum diinisialisasi"], "warnings": []}
    earlier_incomplete = any(g["status"] != "PASS" for g in gates)
    if report["status"] == "ok":
        warn_count = len(report["warnings"])
        gates.append({"gate": 7, "name": "Verifikasi 32-Poin & Studio", "status": "PASS", "detail": f"32-poin lolos (0 error, {warn_count} warning)"})
    elif earlier_incomplete:
        gates.append({"gate": 7, "name": "Verifikasi 32-Poin & Studio", "status": "PENDING", "detail": f"Menunggu gerbang 1-6 selesai ({len(report['errors'])} temuan awal verifier)"})
    else:
        gates.append({"gate": 7, "name": "Verifikasi 32-Poin & Studio", "status": "ERROR", "detail": f"{len(report['errors'])} error, {len(report['warnings'])} warning"})

    ready = all(g["status"] == "PASS" for g in gates) and report["status"] == "ok"
    next_gate = next((g for g in gates if g["status"] != "PASS"), None)
    return {
        "project": folder.name,
        "title": brief.get("Title", folder.name),
        "folder": str(folder.resolve()),
        "episodes": [d.name for d in ep_dirs],
        "historical_mode": bool(report.get("historical_mode", False)),
        "google_flow_safe": bool(report.get("google_flow_safe", True)),
        "gates": gates,
        "ready": ready,
        "next_gate": next_gate,
        "board_exists": (folder / "board.html").exists(),
        "verifier": {
            "status": report["status"],
            "errors": report["errors"],
            "warnings": report["warnings"],
        },
    }


def cmd_status(args: argparse.Namespace) -> int:
    folder = pathlib.Path(args.folder)
    if not folder.exists() or not folder.is_dir():
        print(f"Folder proyek tidak ditemukan: {folder}", file=sys.stderr)
        return 1

    info = inspect_project_status(folder, strict=bool(getattr(args, "strict", False)))
    if args.json:
        print(json.dumps(info, indent=2, ensure_ascii=False))
    else:
        print(f"Microdrama Gate Status — {info['title']} ({info['project']})")
        print("-" * 72)
        for g in info["gates"]:
            tag = f"[{g['status']:7}]"
            print(f"Gate {g['gate']}: {tag} {g['name']} — {g['detail']}")
        print("-" * 72)
        if info["ready"]:
            board_note = "board.html tersedia" if info["board_exists"] else "jalankan `board` untuk membuat board.html"
            print(f"Status Akhir: SIAP PRODUKSI ({board_note})")
        else:
            ng = info["next_gate"]
            print(f"Status Akhir: BELUM SELESAI — Lanjutkan Gate {ng['gate']} ({ng['name']})")

    if args.strict and (not info["ready"] or bool(info["verifier"]["warnings"])):
        return 1
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    folder = pathlib.Path(args.folder)
    if not (folder / "brief.md").exists():
        print(f"Folder bukan proyek Microdrama yang valid: {folder}", file=sys.stderr)
        return 1

    target = getattr(args, "target", "generic") or "generic"
    bundle = build_export_bundle(folder, target=target)
    payload = json.dumps(bundle, indent=2, ensure_ascii=False) + "\n"
    if args.stdout:
        print(payload, end="")
        return 0

    default_name = "microdrama-export.json" if target == "generic" else f"microdrama-export-{target}.json"
    out_path = pathlib.Path(args.out) if args.out else (folder / default_name)
    out_path.write_text(payload, encoding="utf-8")
    print(f"Paket export JSON ({target}) dibuat di: {out_path}")
    return 0


def cmd_export_srt(args: argparse.Namespace) -> int:
    """Export dialogue timing sheets (.srt / .vtt) or NLE timeline (.edl) per episode."""
    folder = pathlib.Path(args.folder)
    if not (folder / "brief.md").exists():
        print(f"Folder bukan proyek Microdrama yang valid: {folder}", file=sys.stderr)
        return 1

    fmt = getattr(args, "format", "srt") or "srt"
    fps = int(getattr(args, "fps", 24))
    if fps <= 0:
        print("--fps harus lebih besar dari 0.", file=sys.stderr)
        return 1
    out_dir = pathlib.Path(args.out) if getattr(args, "out", None) else None
    try:
        written = export_timings(folder, fmt=fmt, ep_filter=getattr(args, "ep", None), out_dir=out_dir, fps=fps)
    except (ValueError, FileNotFoundError) as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(f"Timing sheet {fmt.upper()} dibuat ({len(written)} berkas) di: {written[0].parent if written else folder}")
    return 0


def cmd_board(args: argparse.Namespace) -> int:
    folder = pathlib.Path(args.folder)
    if not (folder / "brief.md").exists():
        print(f"Folder bukan proyek Microdrama yang valid: {folder}", file=sys.stderr)
        return 1

    out_path = pathlib.Path(args.out) if args.out else (folder / "board.html")
    doc_html = build_board_html(folder, verifier, dissect_video.SYMPTOMS)
    out_path.write_text(doc_html, encoding="utf-8")
    print(f"Studio Produksi HTML dibuat di: {out_path}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    check_args = [args.folder]
    if args.json:
        check_args.append("--json")
    if args.strict:
        check_args.append("--strict")
    return verifier.main(check_args)


def cmd_policy_check(args: argparse.Namespace) -> int:
    folder = pathlib.Path(args.folder)
    if not folder.exists() or not folder.is_dir():
        msg = f"Folder proyek tidak ditemukan: {folder}"
        if getattr(args, "json", False):
            print(json.dumps({"status": "error", "errors": [msg]}, indent=2, ensure_ascii=False))
        else:
            print(msg, file=sys.stderr)
        return 2

    report = audit_project_flow_policy(
        folder,
        target_model=getattr(args, "target", None),
        force_historical=bool(getattr(args, "historical", False)),
    )
    strict = bool(getattr(args, "strict", False))
    passed = report["flow_safe"] and (not strict or report["warning_count"] == 0)
    if strict and report["warnings"] and report["status"] == "ok":
        report["status"] = "error"

    if getattr(args, "json", False):
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if passed else 1

    mode_str = "AKTIF (Mode Sejarah Aman)" if report["historical_mode"] else "Standar"
    print(f"Google Flow Policy Guard — {folder.name} (Target: {report['target_model']}, Sejarah: {mode_str})")
    print("-" * 72)
    if report["findings"]:
        print(f"Pelanggaran ({report['violation_count']}):")
        for f in report["findings"]:
            print(f"  - [{f['location']}] {f['reason']}")
            print(f"    Perbaikan: {f['fix']}")
    if report["warnings"]:
        print(f"Peringatan ({report['warning_count']}):")
        for w in report["warnings"]:
            print(f"  ! [{w['location']}] {w['reason']}")
            print(f"    Saran    : {w['fix']}")
    if passed:
        print("Status Kebijakan Google Flow: AMAN (tidak ditemukan nama/kemiripan tokoh berpengaruh).")
        return 0
    return 1


def cmd_sync_plugin(args: argparse.Namespace) -> int:
    repo_root = resolve_repo_root()
    synced_total, drift_total = sync_plugin_bundles(
        repo_root,
        check_only=bool(args.check),
        global_install=bool(args.global_install),
    )
    if args.check:
        if drift_total > 0:
            print(f"[SYNC CHECK FAILED] {drift_total} berkas belum sinkron.", file=sys.stderr)
            return 1
        print("[SYNC CHECK PASSED] 100% SHA-256 parity verified.")
        return 0

    print(f"[SYNC COMPLETE] {synced_total} berkas disinkronkan. 100% SHA-256 parity verified.")
    return 0


def cmd_repo_topics(args: argparse.Namespace) -> int:
    sub_argv: list[str] = []
    if args.check:
        sub_argv.append("--check")
    if args.sync:
        sub_argv.append("--sync")
    if args.token:
        sub_argv.extend(["--token", args.token])
    if args.owner:
        sub_argv.extend(["--owner", args.owner])
    if args.repo:
        sub_argv.extend(["--repo", args.repo])
    if args.output_json:
        sub_argv.append("--json")
    return repo_topics.main(sub_argv)


def cmd_generate_topic(args: argparse.Namespace) -> int:
    sub_argv: list[str] = []
    if args.genre:
        sub_argv.extend(["--genre", args.genre])
    if args.count:
        sub_argv.extend(["--count", str(args.count)])
    if getattr(args, "seed", None) is not None:
        sub_argv.extend(["--seed", str(args.seed)])
    if getattr(args, "lang", None):
        sub_argv.extend(["--lang", args.lang])
    if getattr(args, "episodes", None):
        sub_argv.extend(["--episodes", str(args.episodes)])
    if getattr(args, "combinatorial", False):
        sub_argv.append("--combinatorial")
    if args.list_genres:
        sub_argv.append("--list-genres")
    if args.output_json:
        sub_argv.append("--json")
    return topic_generator.main(sub_argv)


def cmd_dissect(args: argparse.Namespace) -> int:
    return dissect_video.main(args.dissect_args)


def cmd_doctor(args: argparse.Namespace) -> int:
    repo_root = resolve_repo_root()
    local_skill_dir = repo_root / "skills" / "microdrama"
    _, drift = _sync_tree(repo_root, local_skill_dir, ["SKILL.md", "assets", "references"], "local-skill", check_only=True)
    info = {
        "plugin_version": PLUGIN_VERSION,
        "python_version": sys.version.split()[0],
        "python_ok": sys.version_info >= (3, 10),
        "tools": {
            "ffmpeg": shutil.which("ffmpeg"),
            "ffprobe": shutil.which("ffprobe"),
            "whisper": shutil.which("whisper"),
            "git": shutil.which("git"),
        },
        "mcp_server_available": (TOOLS_DIR / "microdrama_mcp.py").exists(),
        "template_dir_ok": resolve_template_dir().is_dir(),
        "local_skill_parity_ok": drift == 0,
        "local_skill_drift_count": drift,
    }
    if getattr(args, "json", False):
        print(json.dumps(info, indent=2, ensure_ascii=False))
        return 0 if info["python_ok"] and info["local_skill_parity_ok"] else 1

    print(f"Microdrama Doctor — v{info['plugin_version']}")
    print("-" * 60)
    print(f"Python       : {info['python_version']} ({'OK' if info['python_ok'] else 'PERLU >= 3.10'})")
    for k, v in info["tools"].items():
        print(f"{k:12} : {v or 'tidak terpasang di PATH (opsional)'}")
    print(f"MCP Server   : {'tersedia' if info['mcp_server_available'] else 'tidak ditemukan'}")
    print(f"Templates    : {'OK' if info['template_dir_ok'] else 'TIDAK DITEMUKAN'}")
    print(f"Plugin Parity: {'100% SHA-256 OK' if info['local_skill_parity_ok'] else f'DRIFT ({drift} berkas)'}")
    return 0 if info["python_ok"] and info["local_skill_parity_ok"] else 1


def cmd_serve(args: argparse.Namespace) -> int:
    folder = pathlib.Path(args.folder).resolve()
    if not (folder / "brief.md").exists():
        print(f"Folder bukan proyek Microdrama yang valid: {folder}", file=sys.stderr)
        return 1

    if not (folder / "board.html").exists():
        cmd_board(argparse.Namespace(folder=str(folder), out=None))

    handler_cls = make_studio_handler(
        folder=folder,
        verifier_module=verifier,
        status_fn=inspect_project_status,
        sync_fn=lambda p: cmd_sync(argparse.Namespace(folder=str(p), dry_run=False, diff=False)),
        rebuild_fn=lambda p: cmd_board(argparse.Namespace(folder=str(p), out=None)),
    )
    host = getattr(args, "host", "127.0.0.1") or "127.0.0.1"
    port = int(getattr(args, "port", 8765))
    server = http.server.ThreadingHTTPServer((host, port), handler_cls)
    print(f"Microdrama Live Studio v4.1 berjalan di http://{host}:{port}/ (Tekan Ctrl+C untuk berhenti)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nLive Studio dihentikan.")
    finally:
        server.server_close()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Microdrama v{PLUGIN_VERSION} Production CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Buat proyek Microdrama baru dari template")
    p_init.add_argument("folder")
    p_init.add_argument("--title", default=None)
    p_init.add_argument("--genre", choices=topic_generator.list_genres(), default=None, help="Terapkan topic otomatis berdasarkan genre")
    p_init.add_argument("--seed", type=int, default=None, help="Seed deterministik saat memakai --genre")
    p_init.add_argument("--force", action="store_true")

    p_add = sub.add_parser("add-ep", help="Tambah episode baru + daftar reuse aset")
    p_add.add_argument("folder")
    p_add.add_argument("ep_num", type=int)
    p_add.add_argument("--title", default=None)
    p_add.add_argument("--force", action="store_true")

    p_stat = sub.add_parser("status", help="Periksa status proyek across Gerbang 0-7")
    p_stat.add_argument("folder")
    p_stat.add_argument("--json", action="store_true")
    p_stat.add_argument("--strict", action="store_true")

    p_sync = sub.add_parser("sync", help="Sinkronkan blok cast/set terkunci & Lampirkan ke seluruh episode")
    p_sync.add_argument("folder")
    p_sync.add_argument("--dry-run", action="store_true", help="Pratinjau perubahan in-memory tanpa menulis berkas")
    p_sync.add_argument("--diff", action="store_true", help="Tampilkan unified diff perubahan")

    p_board = sub.add_parser("board", help="Generate Studio Produksi HTML interaktif (board.html v4.1)")
    p_board.add_argument("folder")
    p_board.add_argument("--out", default=None)

    p_serve = sub.add_parser("serve", help="Jalankan Live Local Studio v4.1 (board.html + media + API lokal)")
    p_serve.add_argument("folder")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8765)

    p_exp = sub.add_parser("export", help="Ekspor paket produksi JSON adaptor multi-model")
    p_exp.add_argument("folder")
    p_exp.add_argument("--target", choices=EXPORT_TARGETS, default="generic", help="Target adaptor model (default: generic)")
    p_exp.add_argument("--out", default=None)
    p_exp.add_argument("--stdout", action="store_true")

    p_srt = sub.add_parser("export-srt", help="Ekspor timing sheet dialog (.srt / .vtt) atau timeline NLE (.edl)")
    p_srt.add_argument("folder")
    p_srt.add_argument("--format", choices=TIMING_FORMATS, default="srt", help="Format keluaran: srt, vtt, atau edl (default: srt)")
    p_srt.add_argument("--fps", type=int, default=24, help="Frame rate SMPTE untuk ekspor EDL (default: 24)")
    p_srt.add_argument("--ep", default=None, help="Filter satu episode (mis. ep01)")
    p_srt.add_argument("--out", default=None, help="Folder keluaran")

    p_chk = sub.add_parser("check", help="Jalankan verifikator 32-poin")
    p_chk.add_argument("folder")
    p_chk.add_argument("--json", action="store_true")
    p_chk.add_argument("--strict", action="store_true")

    p_pol = sub.add_parser("policy-check", help="Audit khusus kebijakan tokoh berpengaruh & konten sejarah Google Flow")
    p_pol.add_argument("folder")
    p_pol.add_argument("--target", choices=EXPORT_TARGETS, default=None, help="Target model (mis. flow, veo31, generic)")
    p_pol.add_argument("--historical", action="store_true", help="Paksa mode konten sejarah aktif")
    p_pol.add_argument("--json", action="store_true")
    p_pol.add_argument("--strict", action="store_true")

    p_dis = sub.add_parser("dissect", help="Jalankan tool bedah video pasca-generate (diagnose/analyze/branch/promote)")
    p_dis.add_argument("dissect_args", nargs=argparse.REMAINDER)

    p_doc = sub.add_parser("doctor", help="Cek kesehatan lingkungan (Python, ffmpeg, MCP, paritas plugin)")
    p_doc.add_argument("--json", action="store_true")

    p_sp = sub.add_parser("sync-plugin", help="Sinkronkan paket plugin ke skills/microdrama dan instalasi global")
    p_sp.add_argument("--check", action="store_true", help="Periksa paritas SHA-256 tanpa menulis berkas")
    p_sp.add_argument("--global", dest="global_install", action="store_true", help="Sinkronkan juga ke instalasi global Gemini/Codex/Claude")

    p_rt = sub.add_parser("repo-topics", help="[Maintainer] Otomatisasi topics & metadata GitHub repository")
    p_rt.add_argument("--check", action="store_true", help="Periksa status keselarasan topics remote vs lokal")
    p_rt.add_argument("--sync", action="store_true", help="Sinkronkan topics & deskripsi ke GitHub via REST API")
    p_rt.add_argument("--token", default=None, help="GitHub Personal Access Token (opsional)")
    p_rt.add_argument("--owner", default=repo_topics.REPO_OWNER, help="GitHub owner/org")
    p_rt.add_argument("--repo", default=repo_topics.REPO_NAME, help="GitHub repository name")
    p_rt.add_argument("--json", dest="output_json", action="store_true", help="Output JSON")

    p_gt = sub.add_parser("generate-topic", help="Buat topik cerita microdrama & hook secara otomatis")
    p_gt.add_argument("--genre", choices=topic_generator.list_genres(), default=None, help="Filter genre topik")
    p_gt.add_argument("--count", type=int, default=1, help="Jumlah topik yang dibuat")
    p_gt.add_argument("--seed", type=int, default=None, help="Seed acak deterministik")
    p_gt.add_argument("--lang", choices=("id", "en"), default="id", help="Bahasa topik (id atau en)")
    p_gt.add_argument("--episodes", type=int, default=3, help="Jumlah episode arc yang disiapkan")
    p_gt.add_argument("--combinatorial", action="store_true", help="Gunakan mesin kombinatorial untuk ide baru")
    p_gt.add_argument("--list-genres", action="store_true", help="Tampilkan daftar genre topik")
    p_gt.add_argument("--json", dest="output_json", action="store_true", help="Output JSON")

    args = parser.parse_args(argv)
    dispatch = {
        "init": cmd_init,
        "add-ep": cmd_add_ep,
        "status": cmd_status,
        "sync": cmd_sync,
        "board": cmd_board,
        "serve": cmd_serve,
        "export": cmd_export,
        "export-srt": cmd_export_srt,
        "check": cmd_check,
        "policy-check": cmd_policy_check,
        "dissect": cmd_dissect,
        "doctor": cmd_doctor,
        "sync-plugin": cmd_sync_plugin,
        "repo-topics": cmd_repo_topics,
        "generate-topic": cmd_generate_topic,
    }
    return dispatch[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
