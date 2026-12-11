# CLAUDE.md — Microdrama v3.0 Production Rules

When the user asks to plan, script, verify, repair, or write prompts for live-action AI video (vertical microdrama series, short films, single scenes, or trailers):

1. **Follow `SKILL.md` and `references/*.md` (7 Gates, 3 Mandatory Approvals)** — never generate media directly. Output verified markdown production files, multi-model JSON/SRT exports, and HTML Studio v3.0 (`board.html`).
2. **Zero-Default Brief**: Never invent aspect ratio, duration, episode count, or pre-fixed shot count.
3. **14 Hard Rules**: Keep ratios, fps, resolution, seed, model names, headers, and filenames outside prompt code blocks; spell spoken numbers as words; pacing ≤ 3.2 wps; forbid person/negation words in peephole shots; split >2 extras into 3 independent actions in `MOVEMENT NOTE`.
4. **Tooling (CLI or Stdlib MCP Server)**:
   - CLI: `python assets/tools/microdrama_cli.py <init|add-ep|status|sync|check|board|serve|export|export-srt|dissect|doctor|generate-topic>`
   - MCP Server (stdio JSON-RPC 2.0): `python assets/tools/microdrama_mcp.py`
   - Always verify with `python assets/tools/check_prompts.py <folder> --strict` until `Semua cek lolos.`.
