"""Pure in-memory bible-to-prompt synchronization engine for Microdrama v4.0.

Zero disk writes in dry-run mode; generates unified diffs for auditability.
"""
from __future__ import annotations

import difflib
import pathlib
import re
import textwrap
from typing import Any

from .parser import TOKEN, baca_cast, baca_set, iter_episode_dirs, rata


def _wrap_text(text: str, width: int = 88) -> str:
    lines: list[str] = []
    for para in text.strip().splitlines():
        if not para.strip():
            lines.append("")
        else:
            lines.append(
                textwrap.fill(para.strip(), width=width, break_long_words=False, break_on_hyphens=False)
            )
    return "\n".join(lines)


def compute_prompt_aset_sync(
    raw: str, cast: dict[str, Any], sets: dict[str, Any]
) -> tuple[str, int]:
    """Return (synced_text, change_count) for a prompt-aset.md file without touching disk."""
    sections = re.split(r"(\n## )", raw)
    if len(sections) <= 1:
        return raw, 0

    changed = 0
    out_parts = [sections[0]]
    for i in range(1, len(sections), 2):
        delim = sections[i]
        sek = sections[i + 1]
        simpan = re.search(r"Simpan sebagai: `([^`]+)` → token `" + TOKEN + "`", sek)
        kode_m = re.search(r"(```[^\n]*\n)(.*?)(```)", sek, re.S)
        if simpan and kode_m:
            _berkas, token = simpan.groups()
            body = kode_m.group(2)
            new_body = body
            if token in cast:
                c = cast[token]
                orang, _, baju = c["panjang"].partition("WARDROBE:")
                new_body = re.sub(
                    r"THE PERSON:.*?(?=\n\s*\nWARDROBE:)",
                    lambda _m: "THE PERSON: " + orang.strip(),
                    new_body,
                    flags=re.S,
                )
                new_body = re.sub(
                    r"WARDROBE:.*?(?=\n\s*\nA clean white sans-serif label)",
                    lambda _m: "WARDROBE:" + baju.rstrip(),
                    new_body,
                    flags=re.S,
                )
            else:
                s = next((v for v in sets.values() if v["token"] == token), None)
                if s:
                    paras = new_body.strip().split("\n\n")
                    if len(paras) >= 3:
                        paras[1] = s["blok"].strip()
                        new_body = "\n\n".join(paras) + "\n"
            if new_body != body:
                sek = sek[: kode_m.start(2)] + new_body + sek[kode_m.end(2) :]
                changed += 1
        out_parts.extend([delim, sek])

    return "".join(out_parts), changed


def _sync_characters_block(char_block: str, cast: dict[str, Any]) -> str:
    lines = char_block.splitlines()
    header = lines[0]
    entries: list[str] = []
    cur: list[str] = []
    for ln in lines[1:]:
        if re.match(r"^[A-Z0-9_ ]+\s+(?:\[gambar_|—)", ln.strip()):
            if cur:
                entries.append(" ".join(cur))
            cur = [ln.strip()]
        elif ln.strip():
            cur.append(ln.strip())
    if cur:
        entries.append(" ".join(cur))

    updated: list[str] = []
    for entry in entries:
        tok_m = re.search(TOKEN, entry)
        if tok_m and tok_m.group(1) in cast:
            c = cast[tok_m.group(1)]
            has_placeholder = "<" in c["pendek"]
            locked_prefix = rata(c["pendek"].split("<")[0])
            entry_norm = rata(entry)
            if locked_prefix not in entry_norm:
                if not has_placeholder:
                    entry = _wrap_text(locked_prefix)
                else:
                    comma_count = locked_prefix.rstrip(", ").count(",") + 1
                    parts = entry_norm.split(",")
                    if len(parts) > comma_count:
                        tail = ", ".join(parts[comma_count:]).strip()
                        entry = _wrap_text(f"{locked_prefix} {tail}")
                    else:
                        entry = _wrap_text(locked_prefix.rstrip(", ") + ".")
            else:
                entry = _wrap_text(entry_norm)
        updated.append(entry)
    return header + "\n" + "\n".join(updated) + "\n\n"


def _entry_end(text: str, start: int, known_starts: list[str]) -> int:
    """Return where the LOCATION entry beginning at `start` ends.

    An entry stops before a blank line, another token line, a `The ... —` lead-in,
    or a line that opens another set/prop block (text-only props may have no lead-in).
    """
    pos = text.find("\n", start)
    while pos != -1:
        nxt = text.find("\n", pos + 1)
        line = text[pos + 1 : nxt if nxt != -1 else len(text)].strip()
        if (
            not line
            or "[gambar_" in line
            or re.match(r"(?:The|A|An)\s[^\u2014\n]{0,60}\s\u2014", line)
            or any(line.startswith(head) for head in known_starts)
        ):
            return pos
        pos = nxt
    return len(text.rstrip())


def _sync_location_block(loc_block: str, sets: dict[str, Any]) -> str:
    new_block = loc_block
    for name, s in sets.items():
        tok = s["token"]
        if not tok:
            continue
        m = re.search(rf"^[^\n]*\[{re.escape(tok)}\]\s*\u2014\s*", new_block, re.M)
        if not m:
            continue
        locked_desc = rata(s["blok"])
        if rata(new_block[m.end() :]).startswith(locked_desc):
            continue
        other_heads = [
            " ".join(v["blok"].split()[:4]) for k, v in sets.items() if k != name and v["blok"].strip()
        ]
        end = _entry_end(new_block, m.end(), other_heads)
        wrapped = _wrap_text(m.group(0) + s["blok"].strip())
        new_block = new_block[: m.start()] + wrapped + new_block[end:]
    return new_block


def compute_prompt_video_sync(
    raw: str, cast: dict[str, Any], sets: dict[str, Any]
) -> tuple[str, int]:
    """Return (synced_text, change_count) for a prompt-video.md file without touching disk."""
    peta: dict[str, str] = {t: c["berkas"] for t, c in cast.items() if c["berkas"]}
    peta.update({s["token"]: s["berkas"] for s in sets.values() if s["token"] and s["berkas"]})

    sections = re.split(r"(\n## )", raw)
    if len(sections) <= 1:
        return raw, 0

    changed = 0
    out_parts = [sections[0]]
    for i in range(1, len(sections), 2):
        delim = sections[i]
        sek = sections[i + 1]
        kode_m = re.search(r"(```[^\n]*\n)(.*?)(```)", sek, re.S)
        if kode_m:
            blk = kode_m.group(2)
            seen_toks: list[str] = []
            for tok in re.findall(TOKEN, blk):
                if tok not in seen_toks:
                    seen_toks.append(tok)
            desired_files = [peta[t] for t in seen_toks if t in peta]
            if desired_files:
                desired_line = "Lampirkan: " + ", ".join(f"`{fn}`" for fn in desired_files)
                if re.search(r"^Lampirkan:.*$", sek, re.M):
                    sek_updated = re.sub(r"^Lampirkan:.*$", lambda _m: desired_line, sek, count=1, flags=re.M)
                    if sek_updated != sek:
                        sek = sek_updated
                        changed += 1

            kode_m = re.search(r"(```[^\n]*\n)(.*?)(```)", sek, re.S)
            assert kode_m is not None
            blk = kode_m.group(2)
            new_blk = blk

            char_m = re.search(r"(CHARACTERS \(from reference images\)\n.*?)(?=\nLOCATION\b)", new_blk, re.S)
            if char_m:
                synced_char = _sync_characters_block(char_m.group(1), cast).rstrip() + "\n"
                if synced_char.split() != char_m.group(1).split():
                    new_blk = new_blk[: char_m.start(1)] + synced_char + new_blk[char_m.end(1) :]

            loc_m = re.search(r"(LOCATION \(from references\)\n.*?)(?=\n(?:CONTINUITY|AUDIO)\b)", new_blk, re.S)
            if loc_m:
                synced_loc = _sync_location_block(loc_m.group(1), sets)
                if synced_loc.split() != loc_m.group(1).split():
                    new_blk = new_blk[: loc_m.start(1)] + synced_loc + new_blk[loc_m.end(1) :]

            if new_blk != blk:
                sek = sek[: kode_m.start(2)] + new_blk + sek[kode_m.end(2) :]
                changed += 1

        out_parts.extend([delim, sek])

    return "".join(out_parts), changed


def sync_project(folder: pathlib.Path, dry_run: bool = False) -> dict[str, Any]:
    """Synchronize cast.md & set.md across all episodes; never writes when dry_run=True."""
    cast = baca_cast(folder)
    sets = baca_set(folder)
    episodes_changed: list[dict[str, Any]] = []
    diffs: dict[str, str] = {}
    total_changes = 0

    for ep in iter_episode_dirs(folder):
        c_aset = 0
        c_vid = 0

        aset_p = ep / "prompt-aset.md"
        if aset_p.exists():
            orig = aset_p.read_text(encoding="utf-8")
            updated, c_aset = compute_prompt_aset_sync(orig, cast, sets)
            if c_aset and updated != orig:
                rel = f"{ep.name}/prompt-aset.md"
                diffs[rel] = "".join(
                    difflib.unified_diff(
                        orig.splitlines(keepends=True),
                        updated.splitlines(keepends=True),
                        fromfile=f"a/{rel}",
                        tofile=f"b/{rel}",
                    )
                )
                if not dry_run:
                    aset_p.write_text(updated, encoding="utf-8")

        vid_p = ep / "prompt-video.md"
        if vid_p.exists():
            orig = vid_p.read_text(encoding="utf-8")
            updated, c_vid = compute_prompt_video_sync(orig, cast, sets)
            if c_vid and updated != orig:
                rel = f"{ep.name}/prompt-video.md"
                diffs[rel] = "".join(
                    difflib.unified_diff(
                        orig.splitlines(keepends=True),
                        updated.splitlines(keepends=True),
                        fromfile=f"a/{rel}",
                        tofile=f"b/{rel}",
                    )
                )
                if not dry_run:
                    vid_p.write_text(updated, encoding="utf-8")

        if c_aset or c_vid:
            episodes_changed.append({"episode": ep.name, "assets_changed": c_aset, "scenes_changed": c_vid})
            total_changes += c_aset + c_vid

    return {
        "dry_run": dry_run,
        "total_changes": total_changes,
        "episodes": episodes_changed,
        "diffs": diffs,
    }
