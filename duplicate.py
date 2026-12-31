"""Exact SHA-256 duplicate file detection (pre-grouped by exact size)."""
from __future__ import annotations
from collections import defaultdict
from typing import Any, Dict, List


def find_duplicates(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    by_size: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    for rec in records:
        by_size[int(rec["size"])].append(rec)

    by_hash: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for bucket in by_size.values():
        if len(bucket) < 2:
            continue
        for rec in bucket:
            digest = rec.get("sha256", "")
            if digest:
                by_hash[digest].append(rec)

    groups: List[Dict[str, Any]] = []
    for sha256, files in by_hash.items():
        if len(files) >= 2:
            size = int(files[0]["size"])
            groups.append({
                "sha256": sha256,
                "size": size,
                "wasted_bytes": size * (len(files) - 1),
                "files": files,
            })
    groups.sort(key=lambda g: g["wasted_bytes"], reverse=True)
    return groups


def count_duplicate_files(groups: List[Dict[str, Any]]) -> int:
    return sum(max(0, len(g["files"]) - 1) for g in groups)
