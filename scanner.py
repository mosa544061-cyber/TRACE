"""Read-only scanner supporting Android SAF content:// URIs and local folders."""
from __future__ import annotations
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from config import CHUNK_SIZE_BYTES
from core.analyzer import analyze_file


def scan_paths(
    targets: List[str | Path],
    compute_md5: bool = True,
    compute_sha1: bool = True,
    chunk_size: int = CHUNK_SIZE_BYTES,
    on_file_done: Optional[Callable[[int, int, Dict[str, Any]], None]] = None,
    on_error: Optional[Callable[[str, str], None]] = None,
) -> List[Dict[str, Any]]:
    discovered: List[str] = []
    for target in targets:
        raw = str(target)
        if raw.startswith("content://"):
            discovered.append(raw)
            continue
        p = Path(raw)
        try:
            if p.is_file():
                discovered.append(str(p))
            elif p.is_dir():
                for child in sorted(p.rglob("*")):
                    try:
                        if child.is_file():
                            discovered.append(str(child))
                    except (PermissionError, OSError) as exc:
                        if on_error:
                            on_error(str(child), str(exc))
            else:
                if on_error:
                    on_error(raw, "Path does not exist or is inaccessible")
        except (PermissionError, OSError) as exc:
            if on_error:
                on_error(raw, str(exc))

    results: List[Dict[str, Any]] = []
    total = len(discovered)
    for idx, fpath in enumerate(discovered, start=1):
        try:
            rec = analyze_file(
                fpath,
                compute_md5=compute_md5,
                compute_sha1=compute_sha1,
                chunk_size=chunk_size,
            )
            results.append(rec)
            if on_file_done:
                on_file_done(idx, total, rec)
        except (PermissionError, OSError, FileNotFoundError) as exc:
            if on_error:
                on_error(fpath, str(exc))
    return results
