"""
utils.py — Shared utilities, including a robust ffmpeg/ffprobe finder
that works even when ffmpeg is installed via winget and not on PATH.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


# ── Common Windows ffmpeg install locations ───────────────────────────────────
_WINGET_BASES = [
    Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet",
    Path(os.environ.get("PROGRAMFILES", "")) / "ffmpeg",
    Path(os.environ.get("PROGRAMFILES(X86)", "")) / "ffmpeg",
    Path("C:/ffmpeg"),
    Path("C:/Program Files/ffmpeg"),
    Path("C:/tools/ffmpeg"),
]

_EXTRA_HINTS = [
    # winget symlinks folder
    Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links",
    # Scoop
    Path(os.environ.get("USERPROFILE", "")) / "scoop" / "shims",
    # Chocolatey
    Path("C:/ProgramData/chocolatey/bin"),
]


def _probe_exe(path: Path) -> bool:
    """Return True if the path exists and ffmpeg runs successfully."""
    if not path.exists():
        return False
    try:
        result = subprocess.run(
            [str(path), "-version"],
            capture_output=True, timeout=5,
        )
        return result.returncode == 0
    except Exception:
        return False


def find_ffmpeg() -> str | None:
    """
    Find the ffmpeg executable, searching:
      1. Standard PATH  (shutil.which)
      2. Common winget / scoop / choco install locations
      3. Recursive search under known base dirs

    Returns the full path string, or None if not found.
    """
    # 1. Standard PATH
    found = shutil.which("ffmpeg")
    if found:
        return found

    # 2. Extra hint directories
    for hint in _EXTRA_HINTS:
        candidate = hint / "ffmpeg.exe"
        if _probe_exe(candidate):
            return str(candidate)

    # 3. Recursive search under winget packages and other base dirs
    for base in _WINGET_BASES:
        if not base.exists():
            continue
        for candidate in base.rglob("ffmpeg.exe"):
            if _probe_exe(candidate):
                return str(candidate)

    return None


def find_ffprobe() -> str | None:
    """Same logic as find_ffmpeg but for ffprobe."""
    found = shutil.which("ffprobe")
    if found:
        return found

    for hint in _EXTRA_HINTS:
        candidate = hint / "ffprobe.exe"
        if _probe_exe(candidate):
            return str(candidate)

    for base in _WINGET_BASES:
        if not base.exists():
            continue
        for candidate in base.rglob("ffprobe.exe"):
            if _probe_exe(candidate):
                return str(candidate)

    return None


# Module-level cache so we only search once per session
_FFMPEG_PATH: str | None = None
_FFPROBE_PATH: str | None = None


def ffmpeg() -> str:
    """Return the ffmpeg path, raising RuntimeError if not found."""
    global _FFMPEG_PATH
    if _FFMPEG_PATH is None:
        _FFMPEG_PATH = find_ffmpeg()
    if _FFMPEG_PATH is None:
        raise RuntimeError(
            "ffmpeg not found.\n"
            "Install it with:  winget install ffmpeg\n"
            "Then restart the app / terminal."
        )
    return _FFMPEG_PATH


def ffprobe() -> str:
    """Return the ffprobe path (falls back to ffmpeg dir if needed)."""
    global _FFPROBE_PATH
    if _FFPROBE_PATH is None:
        _FFPROBE_PATH = find_ffprobe()
        # ffprobe lives next to ffmpeg — try that dir
        if _FFPROBE_PATH is None and _FFMPEG_PATH:
            candidate = Path(_FFMPEG_PATH).parent / "ffprobe.exe"
            if _probe_exe(candidate):
                _FFPROBE_PATH = str(candidate)
    return _FFPROBE_PATH or "ffprobe"


def ffmpeg_available() -> bool:
    """Quick check — True if ffmpeg can be found anywhere."""
    return find_ffmpeg() is not None
