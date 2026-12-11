"""Microdrama v4.0 internal zero-dependency package."""
from __future__ import annotations

import pathlib
from importlib import resources

PLUGIN_VERSION = "4.0.0"

PKG_DIR = pathlib.Path(__file__).resolve().parent
TOOLS_DIR = PKG_DIR.parent


def resolve_repo_root() -> pathlib.Path:
    """Return repository root when running from source checkout."""
    return TOOLS_DIR.parent.parent


def resolve_template_dir() -> pathlib.Path:
    """Resolve template directory in both source tree and installed wheel."""
    source_candidate = TOOLS_DIR.parent / "template"
    if source_candidate.is_dir():
        return source_candidate
    try:
        pkg_candidate = resources.files("microdrama_tools").joinpath("_data", "template")
        p = pathlib.Path(str(pkg_candidate))
        if p.is_dir():
            return p
    except Exception:
        pass
    return source_candidate


def resolve_references_dir() -> pathlib.Path:
    """Resolve references directory in both source tree and installed wheel."""
    source_candidate = resolve_repo_root() / "references"
    if source_candidate.is_dir():
        return source_candidate
    try:
        pkg_candidate = resources.files("microdrama_tools").joinpath("_data", "references")
        p = pathlib.Path(str(pkg_candidate))
        if p.is_dir():
            return p
    except Exception:
        pass
    return source_candidate
