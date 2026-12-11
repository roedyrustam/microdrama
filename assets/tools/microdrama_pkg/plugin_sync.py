"""SHA-256 plugin parity & multi-platform global sync for Microdrama v4.0."""
from __future__ import annotations

import datetime
import hashlib
import json
import pathlib
import shutil
import sys
from typing import Any


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect_plugin_files(base_dir: pathlib.Path, rel_target: str) -> list[pathlib.Path]:
    root = base_dir / rel_target
    if not root.exists():
        return []
    if root.is_file():
        if root.name == ".DS_Store" or root.suffix == ".pyc":
            return []
        return [pathlib.Path(rel_target)]

    collected: list[pathlib.Path] = []
    for item in sorted(root.rglob("*")):
        if not item.is_file():
            continue
        if item.name == ".DS_Store" or item.suffix == ".pyc" or "__pycache__" in item.parts:
            continue
        collected.append(item.relative_to(base_dir))
    return collected


def sync_tree(
    src_base: pathlib.Path,
    dst_base: pathlib.Path,
    targets: list[str],
    label: str,
    check_only: bool,
) -> tuple[int, int]:
    synced = 0
    drift = 0
    for target in targets:
        for rel in collect_plugin_files(src_base, target):
            src_file = src_base / rel
            dst_file = dst_base / rel
            src_hash = sha256_file(src_file)
            dst_hash = sha256_file(dst_file) if dst_file.exists() else None
            if src_hash != dst_hash:
                drift += 1
                if check_only:
                    print(f"[DRIFT:{label}] {rel.as_posix()} differs", file=sys.stderr)
                else:
                    dst_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_file, dst_file)
                    synced += 1
                    print(f"[SYNC:{label}] {rel.as_posix()}")
    return synced, drift


def sync_agents_skill_lock(repo_root: pathlib.Path, agents_dir: pathlib.Path, check_only: bool) -> tuple[int, int]:
    lock_path = agents_dir / ".skill-lock.json"
    if not lock_path.exists():
        if check_only:
            return 0, 0
        lock_data: dict[str, Any] = {"version": 3, "skills": {}}
    else:
        try:
            lock_data = json.loads(lock_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            lock_data = {"version": 3, "skills": {}}

    skills_map = lock_data.setdefault("skills", {})
    skill_hash = sha256_file(repo_root / "SKILL.md")
    existing = skills_map.get("microdrama", {})
    if isinstance(existing, dict) and existing.get("skillFolderHash") == skill_hash:
        return 0, 0

    if check_only:
        print("[DRIFT:agents-lock] microdrama entry missing or stale in .skill-lock.json", file=sys.stderr)
        return 0, 1

    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    skills_map["microdrama"] = {
        "source": "roedyrustam/microdarama",
        "sourceType": "github",
        "sourceUrl": "https://github.com/roedyrustam/microdarama.git",
        "skillPath": "skills/microdrama/SKILL.md",
        "skillFolderHash": skill_hash,
        "installedAt": existing.get("installedAt", now_iso) if isinstance(existing, dict) else now_iso,
        "updatedAt": now_iso,
    }
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text(json.dumps(lock_data, indent=2) + "\n", encoding="utf-8")
    print("[SYNC:agents-lock] registered microdrama in ~/.agents/.skill-lock.json")
    return 1, 0


def sync_plugin_bundles(repo_root: pathlib.Path, check_only: bool = False, global_install: bool = False) -> tuple[int, int]:
    local_skill_dir = repo_root / "skills" / "microdrama"
    skill_targets = ["SKILL.md", "assets", "references"]

    synced_total = 0
    drift_total = 0

    s_local, d_local = sync_tree(repo_root, local_skill_dir, skill_targets, "local-skill", check_only)
    synced_total += s_local
    drift_total += d_local

    if global_install:
        home = pathlib.Path.home()
        bundle_targets = [
            "plugin.json",
            "gemini-extension.json",
            "pyproject.toml",
            ".claude-plugin",
            ".codex-plugin",
            ".codex",
            ".cursor",
            "CLAUDE.md",
            "CODEX.md",
            "README.md",
            "PRD.md",
            "ERD.md",
            "DOCUMENTATION.md",
            "CHANGELOG.md",
            "LICENSE",
            "icon.svg",
            "SKILL.md",
            "agents",
            "rules",
            "assets",
            "references",
            "skills",
        ]
        gemini_dir = home / ".gemini"
        for target_dir, targets, label in [
            (gemini_dir / "config" / "plugins" / "microdrama", bundle_targets, "gemini-plugin"),
            (gemini_dir / "skills" / "microdrama", skill_targets, "gemini-skill"),
            (gemini_dir / "extensions" / "microdrama", bundle_targets, "gemini-extension"),
        ]:
            if target_dir.resolve() == repo_root.resolve():
                continue
            s_cnt, d_cnt = sync_tree(repo_root, target_dir, targets, label, check_only)
            synced_total += s_cnt
            drift_total += d_cnt

        codex_dir = home / ".codex"
        for src_base, dst_dir, targets, label in [
            (repo_root, codex_dir / "skills" / "microdrama", skill_targets, "codex-skill"),
            (repo_root, codex_dir / "plugins" / "microdrama", bundle_targets, "codex-plugin"),
            (repo_root, codex_dir, ["CODEX.md"], "codex-entry"),
            (repo_root / ".codex", codex_dir, ["rules"], "codex-rules"),
        ]:
            s_cnt, d_cnt = sync_tree(src_base, dst_dir, targets, label, check_only)
            synced_total += s_cnt
            drift_total += d_cnt

        claude_dir = home / ".claude"
        s_cl, d_cl = sync_tree(repo_root, claude_dir / "skills" / "microdrama", skill_targets, "claude-skill", check_only)
        synced_total += s_cl
        drift_total += d_cl

        agents_dir = home / ".agents"
        s_ag, d_ag = sync_tree(repo_root, agents_dir / "skills" / "microdrama", skill_targets, "agents-skill", check_only)
        synced_total += s_ag
        drift_total += d_ag
        s_lk, d_lk = sync_agents_skill_lock(repo_root, agents_dir, check_only)
        synced_total += s_lk
        drift_total += d_lk

    return synced_total, drift_total
