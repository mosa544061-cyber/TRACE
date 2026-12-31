"""Offline SQLite persistence for scan history, baselines, and app settings."""
from __future__ import annotations
import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List


class TraceStorage:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS scan_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    label TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    file_count INTEGER NOT NULL,
                    low_count INTEGER NOT NULL,
                    medium_count INTEGER NOT NULL,
                    high_count INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS file_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    path TEXT NOT NULL,
                    size INTEGER NOT NULL,
                    last_modified REAL DEFAULT 0,
                    extension TEXT DEFAULT '',
                    mime_type TEXT DEFAULT 'application/octet-stream',
                    detected_type TEXT NOT NULL,
                    category TEXT DEFAULT 'binary',
                    header_hex TEXT DEFAULT '',
                    sha256 TEXT NOT NULL,
                    sha1 TEXT DEFAULT '',
                    md5 TEXT DEFAULT '',
                    entropy REAL DEFAULT 0,
                    risk_level TEXT NOT NULL,
                    risk_score INTEGER DEFAULT 0,
                    indicators_json TEXT DEFAULT '[]',
                    FOREIGN KEY(session_id) REFERENCES scan_sessions(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS baselines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    entries_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )

    def save_scan(self, label: str, records: List[Dict[str, Any]]) -> int:
        low = sum(1 for r in records if r["risk_level"] == "LOW")
        med = sum(1 for r in records if r["risk_level"] == "MEDIUM")
        high = sum(1 for r in records if r["risk_level"] == "HIGH")
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO scan_sessions (label, created_at, file_count, low_count, medium_count, high_count) VALUES (?, ?, ?, ?, ?, ?)",
                (label, time.time(), len(records), low, med, high),
            )
            session_id = int(cur.lastrowid)
            conn.executemany(
                """
                INSERT INTO file_records
                (session_id, name, path, size, last_modified, extension, mime_type, detected_type, category, header_hex, sha256, sha1, md5, entropy, risk_level, risk_score, indicators_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        session_id, r["name"], r["path"], r["size"],
                        r.get("last_modified", 0.0), r.get("extension", ""),
                        r.get("mime_type", "application/octet-stream"),
                        r["detected_type"], r.get("category", "binary"),
                        r.get("header_hex", ""), r["sha256"], r.get("sha1", ""),
                        r.get("md5", ""), r.get("entropy", 0.0), r["risk_level"],
                        r.get("risk_score", 0),
                        json.dumps(r.get("indicators", []), ensure_ascii=False),
                    )
                    for r in records
                ],
            )
        return session_id

    def list_sessions(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM scan_sessions ORDER BY created_at DESC").fetchall()
            return [dict(r) for r in rows]

    def get_session_records(self, session_id: int) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM file_records WHERE session_id = ? ORDER BY id ASC", (session_id,)).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["indicators"] = json.loads(d.pop("indicators_json") or "[]")
                out.append(d)
            return out

    def delete_session(self, session_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM scan_sessions WHERE id = ?", (session_id,))

    def clear_all_sessions(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM scan_sessions")

    def save_baseline(self, name: str, records: List[Dict[str, Any]]) -> int:
        entries = [
            {"path": r["path"], "name": r["name"], "size": r["size"], "sha256": r["sha256"]}
            for r in records
        ]
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO baselines (name, created_at, entries_json) VALUES (?, ?, ?)",
                (name, time.time(), json.dumps(entries, ensure_ascii=False)),
            )
            return int(cur.lastrowid)

    def list_baselines(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM baselines ORDER BY created_at DESC").fetchall()
            return [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "created_at": r["created_at"],
                    "entries": json.loads(r["entries_json"] or "[]"),
                }
                for r in rows
            ]

    def delete_baseline(self, baseline_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM baselines WHERE id = ?", (baseline_id,))

    def get_setting(self, key: str, default: str = "") -> str:
        with self._connect() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
            return str(row["value"]) if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )
