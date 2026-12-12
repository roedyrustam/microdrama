# CLAUDE.md — Microdrama v4.1 Production Rules

When the user asks to plan, script, verify, repair, or write prompts for live-action AI video (vertical microdrama series, short films, single scenes, or trailers):

1. **Follow `SKILL.md` and `references/*.md` (7 Gates, 3 Mandatory Approvals)** — never generate media directly. Output verified markdown production files, multi-model JSON/SRT/VTT/EDL exports, and HTML Studio v4.1 (`board.html`).
2. **Zero-Default Brief**: Never invent aspect ratio, duration, episode count, or pre-fixed shot count.
3. **15 Hard Rules**: Keep ratios, fps, resolution, seed, model names, headers, and filenames outside prompt code blocks; spell spoken numbers as words; pacing ≤ 3.2 wps; forbid person/negation words in peephole shots; split >2 extras into 3 independent actions in `MOVEMENT NOTE`; enforce Google Flow Prominent-People & Historical Policy safety (`references/google-flow-policy.md`, zero real public figure names/likeness cues even in `Avoid:`).
4. **Tooling (CLI or Stdlib MCP Server)**:
   - CLI: `python assets/tools/microdrama_cli.py <init|add-ep|status|sync|check|policy-check|board|serve|export|export-srt|dissect|doctor|generate-topic>`
   - MCP Server (stdio JSON-RPC 2.0): `python assets/tools/microdrama_mcp.py`
   - Always verify with `python assets/tools/check_prompts.py <folder> --strict` and `policy-check <folder> --target flow --strict` until `Semua cek lolos.`.
