"""Baseline SHA-256 integrity comparison engine."""
from __future__ import annotations
from typing import Any, Dict, List


def compare_with_baseline(
    baseline_entries: List[Dict[str, Any]],
    current_records: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    base_map = {e["path"]: e for e in baseline_entries}
    curr_map = {r["path"]: r for r in current_records}
    results: List[Dict[str, Any]] = []

    for path, curr in curr_map.items():
        base = base_map.get(path)
        if not base:
            results.append({
                "path": path,
                "name": curr["name"],
                "status": "new",
                "new_hash": curr["sha256"],
            })
        elif base["sha256"] != curr["sha256"]:
            results.append({
                "path": path,
                "name": curr["name"],
                "status": "modified",
                "old_hash": base["sha256"],
                "new_hash": curr["sha256"],
            })
        else:
            results.append({
                "path": path,
                "name": curr["name"],
                "status": "unchanged",
                "old_hash": base["sha256"],
                "new_hash": curr["sha256"],
            })

    for path, base in base_map.items():
        if path not in curr_map:
            results.append({
                "path": path,
                "name": base["name"],
                "status": "missing",
                "old_hash": base["sha256"],
            })

    rank = {"modified": 0, "missing": 1, "new": 2, "unchanged": 3}
    results.sort(key=lambda x: rank[x["status"]])
    return results
