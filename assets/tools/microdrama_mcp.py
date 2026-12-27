#!/usr/bin/env python3
"""Zero-dependency Model Context Protocol (MCP) stdio JSON-RPC 2.0 server for Microdrama v4.1.

Exposes:
- 15 Native Tools (CLI, 32-point verifier, Google Flow policy guard, multi-model & NLE/SRT/VTT/EDL exporters,
  combinatorial topic generator, 26-symptom dissector, analyze/branch/promote, doctor)
- MCP Resources (microdrama://references/<name>, microdrama://templates/<name>)
- MCP Prompts (7-Gate interactive workflow prompts)

Requires Python 3.10+ stdlib only.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import pathlib
import sys
from typing import Any

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import check_prompts  # noqa: E402
import dissect_video  # noqa: E402
import microdrama_cli  # noqa: E402
import topic_generator  # noqa: E402
from microdrama_pkg import (  # noqa: E402
    PLUGIN_VERSION,
    resolve_references_dir,
    resolve_template_dir,
)
from microdrama_pkg.policy_guard import audit_project_flow_policy  # noqa: E402

SERVER_NAME = "microdrama-mcp"
SERVER_VERSION = PLUGIN_VERSION
PROTOCOL_VERSION = "2024-11-05"

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "microdrama_init",
        "description": "Initialize a new Microdrama project folder from templates (optionally with an automated genre topic).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "folder": {"type": "string", "description": "Target project directory path."},
                "title": {"type": "string", "description": "Optional project title."},
                "genre": {"type": "string", "enum": topic_generator.list_genres()},
                "seed": {"type": "integer"},
                "force": {"type": "boolean", "default": False},
            },
            "required": ["folder"],
        },
    },
    {
        "name": "microdrama_add_ep",
        "description": "Add a new episode folder (epNN) and auto-populate reused assets from previous episodes.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "folder": {"type": "string"},
                "ep_num": {"type": "integer", "minimum": 1},
                "title": {"type": "string"},
                "force": {"type": "boolean", "default": False},
            },
            "required": ["folder", "ep_num"],
        },
    },
    {
        "name": "microdrama_status",
        "description": "Inspect Gate 0-7 readiness and identify the next required gate without modifying files.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "folder": {"type": "string"},
                "strict": {"type": "boolean", "default": False},
            },
            "required": ["folder"],
        },
    },
    {
        "name": "microdrama_sync",
        "description": "Propagate locked cast.md/set.md blocks and Lampirkan attachments across all episodes (pure in-memory on dry_run).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "folder": {"type": "string"},
                "dry_run": {"type": "boolean", "default": False},
                "diff": {"type": "boolean", "default": False},
            },
            "required": ["folder"],
        },
    },
    {
        "name": "microdrama_check",
        "description": "Run the 32-point static, semantic & Google Flow policy verifier on a Microdrama project.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "folder": {"type": "string"},
                "strict": {"type": "boolean", "default": False},
            },
            "required": ["folder"],
        },
    },
    {
        "name": "microdrama_policy_check",
        "description": "Audit a Microdrama project against Google Flow Prominent-People & Historical Content policies (no real public figure names/likeness cues, even in Avoid:).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "folder": {"type": "string"},
                "target": {"type": "string", "enum": list(microdrama_cli.EXPORT_TARGETS)},
                "historical": {"type": "boolean", "default": False},
                "strict": {"type": "boolean", "default": False},
            },
            "required": ["folder"],
        },
    },
    {
        "name": "microdrama_export",
        "description": "Export model-adaptive production JSON bundle (generic, flow, kling, seedance, veo31, sora2, runway, comfyui).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "folder": {"type": "string"},
                "target": {"type": "string", "enum": list(microdrama_cli.EXPORT_TARGETS), "default": "generic"},
                "out": {"type": "string"},
            },
            "required": ["folder"],
        },
    },
    {
        "name": "microdrama_export_srt",
        "description": "Export per-episode dialogue timing sheets (.srt / .vtt) or NLE timeline (.edl).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "folder": {"type": "string"},
                "format": {"type": "string", "enum": list(microdrama_cli.TIMING_FORMATS), "default": "srt"},
                "fps": {"type": "integer", "default": 24},
                "ep": {"type": "string"},
                "out": {"type": "string"},
            },
            "required": ["folder"],
        },
    },
    {
        "name": "microdrama_board",
        "description": "Build the standalone HTML Production Studio (board.html v4.1).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "folder": {"type": "string"},
                "out": {"type": "string"},
            },
            "required": ["folder"],
        },
    },
    {
        "name": "microdrama_generate_topic",
        "description": "Generate high-retention vertical microdrama story topics, hooks, multi-episode arcs, and rubric scores.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "genre": {"type": "string", "enum": topic_generator.list_genres()},
                "count": {"type": "integer", "minimum": 1, "default": 1},
                "seed": {"type": "integer"},
                "lang": {"type": "string", "enum": ["id", "en"], "default": "id"},
                "episodes": {"type": "integer", "minimum": 1, "default": 3},
                "combinatorial": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "microdrama_diagnose",
        "description": "Query the 26-symptom post-generation defect matrix (including Google Flow prominent-people rejections) for root cause and surgical prompt fix.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
            },
        },
    },
    {
        "name": "microdrama_dissect_analyze",
        "description": "Analyze a generated MP4 clip with ffmpeg (cut drift, freeze-frame detection, contact sheets, optional Whisper dialogue check).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "video": {"type": "string", "description": "Path to generated .mp4 clip."},
                "prompt": {"type": "string", "description": "Path to epNN/prompt-video.md."},
                "scene": {"type": "integer", "minimum": 1, "default": 1},
                "threshold": {"type": "number", "default": 0.25},
                "burn_timecode": {"type": "boolean", "default": False},
                "verify_dialogue": {"type": "boolean", "default": False},
                "out_dir": {"type": "string"},
            },
            "required": ["video", "prompt"],
        },
    },
    {
        "name": "microdrama_branch",
        "description": "Branch prompt-video.md into prompt-video-vN.md for surgical post-generation repair.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt_file": {"type": "string"},
                "note": {"type": "string", "default": ""},
            },
            "required": ["prompt_file"],
        },
    },
    {
        "name": "microdrama_promote",
        "description": "Promote a winning prompt-video-vN.md branch back to canonical prompt-video.md with backup.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "version_file": {"type": "string"},
            },
            "required": ["version_file"],
        },
    },
    {
        "name": "microdrama_doctor",
        "description": "Check Python version, optional ffmpeg/ffprobe/whisper binaries, templates, and plugin SHA-256 parity.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]

PROMPT_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "gate-1-brief",
        "description": "Gate 1: Zero-Default two-card brief interview (never guess ratio, duration, or episode count).",
        "arguments": [{"name": "project_folder", "description": "Target project folder", "required": True}],
    },
    {
        "name": "gate-2-konsep",
        "description": "Gate 2 -> Approval 1: Draft konsep.md with logline, 3-line premise, arc, 3 distinct hooks, and 9-point rubric.",
        "arguments": [{"name": "project_folder", "description": "Target project folder", "required": True}],
    },
    {
        "name": "gate-3-cast-set",
        "description": "Gate 3 -> Approval 2: Lock cast.md (6 traits + WARDROBE + optional VOICE, Ordinary Faces Rule) and set.md.",
        "arguments": [{"name": "project_folder", "description": "Target project folder", "required": True}],
    },
    {
        "name": "gate-4-naskah",
        "description": "Gate 4 -> Approval 3: Write epNN/naskah.md with numbered dialogue, shot list, 180-degree rule, Risky Shots, and 4-30s split.",
        "arguments": [
            {"name": "project_folder", "description": "Target project folder", "required": True},
            {"name": "episode", "description": "Episode code (e.g. ep01)", "required": False},
        ],
    },
    {
        "name": "gate-5-prompt-aset",
        "description": "Gate 5: Write epNN/prompt-aset.md for new assets only (3-panel character sheets + 24mm empty set plates).",
        "arguments": [
            {"name": "project_folder", "description": "Target project folder", "required": True},
            {"name": "episode", "description": "Episode code (e.g. ep01)", "required": False},
        ],
    },
    {
        "name": "gate-6-prompt-video",
        "description": "Gate 6: Write epNN/prompt-video.md (11 ordered blocks + optional CONTINUITY) and run microdrama_sync.",
        "arguments": [
            {"name": "project_folder", "description": "Target project folder", "required": True},
            {"name": "episode", "description": "Episode code (e.g. ep01)", "required": False},
        ],
    },
    {
        "name": "gate-7-verify-repair",
        "description": "Gate 7: Run 32-point verifier (--strict), build Live Studio v4.1, export bundles, or dissect post-gen defects.",
        "arguments": [{"name": "project_folder", "description": "Target project folder", "required": True}],
    },
]


def list_resources() -> list[dict[str, Any]]:
    """Enumerate Microdrama reference manuals and templates as MCP resources."""
    resources_out: list[dict[str, Any]] = []
    ref_dir = resolve_references_dir()
    if ref_dir.is_dir():
        for f in sorted(ref_dir.glob("*.md")):
            resources_out.append(
                {
                    "uri": f"microdrama://references/{f.name}",
                    "name": f"Reference: {f.stem}",
                    "description": f"Microdrama production manual ({f.name})",
                    "mimeType": "text/markdown",
                }
            )
    tpl_dir = resolve_template_dir()
    if tpl_dir.is_dir():
        for f in sorted(tpl_dir.glob("*.md")):
            resources_out.append(
                {
                    "uri": f"microdrama://templates/{f.name}",
                    "name": f"Template: {f.stem}",
                    "description": f"Microdrama blank scaffold ({f.name})",
                    "mimeType": "text/markdown",
                }
            )
    return resources_out


def read_resource(uri: str) -> dict[str, Any]:
    """Read a microdrama://references/<file> or microdrama://templates/<file> resource."""
    if uri.startswith("microdrama://references/"):
        fname = pathlib.Path(uri.removeprefix("microdrama://references/")).name
        target = resolve_references_dir() / fname
    elif uri.startswith("microdrama://templates/"):
        fname = pathlib.Path(uri.removeprefix("microdrama://templates/")).name
        target = resolve_template_dir() / fname
    else:
        raise ValueError(f"URI resource tidak dikenal: {uri}")

    if not target.exists() or not target.is_file():
        raise FileNotFoundError(f"Resource tidak ditemukan: {uri}")
    return {
        "contents": [
            {
                "uri": uri,
                "mimeType": "text/markdown",
                "text": target.read_text(encoding="utf-8"),
            }
        ]
    }


def get_prompt(name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return structured MCP prompt instructions for a requested Microdrama gate."""
    args = arguments or {}
    folder = args.get("project_folder", "<folder_proyek>")
    ep = args.get("episode", "ep01")
    templates: dict[str, tuple[str, str]] = {
        "gate-1-brief": (
            "Gate 1 Brief Interview",
            f"Read `microdrama://references/brief.md`. Conduct at most two 4-question cards for `{folder}` under the Zero-Default Rule (never guess aspect ratio, duration, or episode count; never ask shot count). Write `{folder}/brief.md`.",
        ),
        "gate-2-konsep": (
            "Gate 2 Concept & Rubric (Approval 1)",
            f"Read `microdrama://references/konsep.md` and `microdrama://references/copywriting.md`. Write `{folder}/konsep.md` with logline, 3-line premise, episode arc, 3 distinct hook formulas, and 9-point rubric (>=4 each, >=4.3 avg, Yes/Yes). STOP for Approval 1.",
        ),
        "gate-3-cast-set": (
            "Gate 3 Cast, Set & Prop Bible (Approval 2)",
            f"Read `microdrama://references/cast.md` and `microdrama://references/google-flow-policy.md`. Lock `{folder}/cast.md` (6-trait long form + WARDROBE + optional VOICE + short form, Ordinary Faces Rule, and original fictional non-famous characters for historical stories) and `{folder}/set.md`. STOP for Approval 2.",
        ),
        "gate-4-naskah": (
            "Gate 4 Script & Shot List (Approval 3)",
            f"Write `{folder}/{ep}/naskah.md` with numbered dialogue (s01..sNN, numbers spelled as words, <=3.2 wps), shot list with zero consecutive identical camera positions, 180-degree eyeline discipline, Risky Shots table, and 4-30s scene split. STOP for Approval 3.",
        ),
        "gate-5-prompt-aset": (
            "Gate 5 Asset Prompts",
            f"Read `microdrama://references/prompt-aset.md` and `microdrama://references/google-flow-policy.md`. Write `{folder}/{ep}/prompt-aset.md` for NEW assets only (reuse prior episode assets via `Pakai ulang`). Character sheets must be 3-panel with printed name label and ZERO real prominent figure names/likenesses (even in Avoid:); set plates 24mm with `absolutely no people`.",
        ),
        "gate-6-prompt-video": (
            "Gate 6 11-Block Video Prompts",
            f"Read `microdrama://references/prompt-video.md`, `microdrama://references/model-profiles.md`, and `microdrama://references/google-flow-policy.md`. Write `{folder}/{ep}/prompt-video.md` with 11 ordered blocks (+ optional CONTINUITY, Dual-Location Triad when >1 location plate, and non-likeness framing for historical content). Then run `microdrama_sync` on `{folder}`.",
        ),
        "gate-7-verify-repair": (
            "Gate 7 Verification, Studio & Repair",
            f"Run `microdrama_check` (strict=true) and `microdrama_policy_check` on `{folder}` until 32 checks pass. Build `board.html` via `microdrama_board` and export model JSON (`microdrama_export`, including `--target flow`) or SRT/VTT/EDL (`microdrama_export_srt`). For clip defects, run `microdrama_diagnose` and `microdrama_dissect_analyze`.",
        ),
    }
    if name not in templates:
        raise KeyError(f"Prompt MCP tidak dikenal: {name}")
    desc, text = templates[name]
    return {
        "description": desc,
        "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
    }


def _capture_cli(fn: Any, args: argparse.Namespace) -> dict[str, Any]:
    buf_out = io.StringIO()
    buf_err = io.StringIO()
    with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
        rc = fn(args)
    return {"exit_code": rc, "stdout": buf_out.getvalue().strip(), "stderr": buf_err.getvalue().strip()}


def dispatch_tool(name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute a registered Microdrama MCP tool and return structured JSON payload."""
    args = arguments or {}

    if name == "microdrama_init":
        ns = argparse.Namespace(
            folder=args["folder"],
            title=args.get("title"),
            genre=args.get("genre"),
            seed=args.get("seed"),
            force=bool(args.get("force", False)),
        )
        return _capture_cli(microdrama_cli.cmd_init, ns)

    if name == "microdrama_add_ep":
        ns = argparse.Namespace(
            folder=args["folder"],
            ep_num=int(args["ep_num"]),
            title=args.get("title"),
            force=bool(args.get("force", False)),
        )
        return _capture_cli(microdrama_cli.cmd_add_ep, ns)

    if name == "microdrama_status":
        folder = pathlib.Path(args["folder"])
        return microdrama_cli.inspect_project_status(folder, strict=bool(args.get("strict", False)))

    if name == "microdrama_sync":
        ns = argparse.Namespace(
            folder=args["folder"],
            dry_run=bool(args.get("dry_run", False)),
            diff=bool(args.get("diff", False)),
        )
        return _capture_cli(microdrama_cli.cmd_sync, ns)

    if name == "microdrama_check":
        folder = pathlib.Path(args["folder"])
        return check_prompts.run_checks(folder, strict=bool(args.get("strict", False)))

    if name == "microdrama_policy_check":
        folder = pathlib.Path(args["folder"])
        report = audit_project_flow_policy(
            folder,
            target_model=args.get("target"),
            force_historical=bool(args.get("historical", False)),
        )
        if bool(args.get("strict", False)) and report["warnings"] and report["status"] == "ok":
            report["status"] = "error"
        return report

    if name == "microdrama_export":
        folder = pathlib.Path(args["folder"])
        target = str(args.get("target") or "generic")
        bundle = microdrama_cli.build_export_bundle(folder, target=target)
        if args.get("out"):
            out_path = pathlib.Path(args["out"])
            out_path.write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            return {"written_to": str(out_path), "target": target, "episodes": len(bundle["episodes"])}
        return bundle

    if name == "microdrama_export_srt":
        ns = argparse.Namespace(
            folder=args["folder"],
            format=args.get("format", "srt"),
            fps=int(args.get("fps", 24)),
            ep=args.get("ep"),
            out=args.get("out"),
        )
        return _capture_cli(microdrama_cli.cmd_export_srt, ns)

    if name == "microdrama_board":
        ns = argparse.Namespace(folder=args["folder"], out=args.get("out"))
        return _capture_cli(microdrama_cli.cmd_board, ns)

    if name == "microdrama_generate_topic":
        topics = topic_generator.generate_topics(
            genre=args.get("genre"),
            count=int(args.get("count", 1)),
            seed=args.get("seed"),
            lang=str(args.get("lang", "id")),
            episodes=int(args.get("episodes", 3)),
            combinatorial=bool(args.get("combinatorial", False)),
        )
        return {"count": len(topics), "topics": topics}

    if name == "microdrama_diagnose":
        ns = argparse.Namespace(query=args.get("query", ""), list=not bool(args.get("query")), output_json=True)
        res = _capture_cli(dissect_video.cmd_diagnose, ns)
        if res["stdout"]:
            try:
                return json.loads(res["stdout"])
            except json.JSONDecodeError:
                pass
        return res

    if name == "microdrama_dissect_analyze":
        ns = argparse.Namespace(
            video=args["video"],
            prompt=args["prompt"],
            scene=int(args.get("scene", 1)),
            threshold=float(args.get("threshold", 0.25)),
            burn_timecode=bool(args.get("burn_timecode", False)),
            verify_dialogue=bool(args.get("verify_dialogue", False)),
            out_dir=args.get("out_dir"),
            output_json=True,
        )
        res = _capture_cli(dissect_video.cmd_analyze, ns)
        if res["stdout"]:
            try:
                return json.loads(res["stdout"])
            except json.JSONDecodeError:
                pass
        return res

    if name == "microdrama_branch":
        ns = argparse.Namespace(prompt_file=args["prompt_file"], note=args.get("note", ""))
        return _capture_cli(dissect_video.cmd_branch, ns)

    if name == "microdrama_promote":
        ns = argparse.Namespace(version_file=args["version_file"])
        return _capture_cli(dissect_video.cmd_promote, ns)

    if name == "microdrama_doctor":
        ns = argparse.Namespace(json=True)
        res = _capture_cli(microdrama_cli.cmd_doctor, ns)
        if res["stdout"]:
            try:
                return json.loads(res["stdout"])
            except json.JSONDecodeError:
                pass
        return res

    raise KeyError(f"Tool MCP tidak dikenal: {name}")


def handle_rpc_request(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 request and return response dict (or None for notifications)."""
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}, "resources": {}, "prompts": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOL_DEFINITIONS}}

    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": list_resources()}}

    if method == "resources/read":
        uri = str(params.get("uri", ""))
        try:
            return {"jsonrpc": "2.0", "id": req_id, "result": read_resource(uri)}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32002, "message": str(exc)}}

    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"prompts": PROMPT_DEFINITIONS}}

    if method == "prompts/get":
        p_name = str(params.get("name", ""))
        p_args = params.get("arguments") or {}
        try:
            return {"jsonrpc": "2.0", "id": req_id, "result": get_prompt(p_name, p_args)}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": str(exc)}}

    if method == "tools/call":
        tool_name = params.get("name", "")
        tool_args = params.get("arguments") or {}
        try:
            payload = dispatch_tool(tool_name, tool_args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, indent=2, ensure_ascii=False)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error executing {tool_name}: {exc}"}],
                    "isError": True,
                },
            }

    if req_id is None:
        return None
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Microdrama v{PLUGIN_VERSION} Stdlib MCP Server (stdio JSON-RPC 2.0)")
    parser.add_argument("--list-tools", action="store_true", help="Print registered MCP tool schemas and exit")
    parser.add_argument("--list-resources", action="store_true", help="Print registered MCP resources and exit")
    parser.add_argument("--list-prompts", action="store_true", help="Print registered MCP prompts and exit")
    args = parser.parse_args(argv)

    if args.list_tools:
        print(json.dumps(TOOL_DEFINITIONS, indent=2, ensure_ascii=False))
        return 0
    if args.list_resources:
        print(json.dumps(list_resources(), indent=2, ensure_ascii=False))
        return 0
    if args.list_prompts:
        print(json.dumps(PROMPT_DEFINITIONS, indent=2, ensure_ascii=False))
        return 0

    # JSON-RPC over stdio is UTF-8; Windows would otherwise decode with the ANSI code page.
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            err = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}
            sys.stdout.write(json.dumps(err, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue
        if not isinstance(msg, dict):
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}
        else:
            resp = handle_rpc_request(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
