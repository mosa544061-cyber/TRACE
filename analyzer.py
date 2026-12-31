"""Single-pass streaming file analyzer supporting Android SAF content:// URIs.
Computes SHA-256, SHA-1, MD5, magic-bytes signature, APK check, entropy, and risk score.
"""
from __future__ import annotations
import hashlib
import math
import mimetypes
import re
from collections import Counter
from typing import Any, Callable, Dict, List, Optional, Tuple

from android_compat import get_file_metadata, iter_file_chunks
from core.risk_engine import evaluate_risk

SIGNATURES: List[Tuple[bytes, str, str, Tuple[str, ...], bool]] = [
    (b"\x89PNG\r\n\x1a\n", "PNG Image", "image", ("png",), False),
    (b"\xff\xd8\xff", "JPEG Image", "image", ("jpg", "jpeg", "jpe", "jfif"), False),
    (b"GIF8", "GIF Image", "image", ("gif",), False),
    (b"BM", "BMP Image", "image", ("bmp", "dib"), False),
    (b"%PDF-", "PDF Document", "document", ("pdf",), False),
    (b"{\\rtf", "RTF Document", "document", ("rtf",), False),
    (b"SQLite format 3\x00", "SQLite 3 Database", "database", ("sqlite", "sqlite3", "db", "db3"), False),
    (b"\x7fELF", "Linux/Android ELF Binary", "executable", ("elf", "so", "bin", "o"), True),
    (b"MZ", "Windows PE Executable (MZ)", "executable", ("exe", "dll", "sys", "scr", "com"), True),
    (b"dex\n", "Dalvik DEX Bytecode", "executable", ("dex",), True),
    (b"\xca\xfe\xba\xbe", "Java Class Bytecode", "executable", ("class",), True),
    (b"\x00asm", "WebAssembly Module", "executable", ("wasm",), True),
    (b"Rar!\x1a\x07", "RAR Archive", "archive", ("rar",), False),
    (b"7z\xbc\xaf\x27\x1c", "7-Zip Archive", "archive", ("7z",), False),
    (b"\x1f\x8b", "GZIP Archive", "archive", ("gz", "tgz"), False),
    (b"PK\x03\x04", "ZIP / OpenXML / APK Container", "archive", ("zip", "apk", "aab", "jar", "docx", "xlsx", "pptx", "epub"), False),
    (b"ID3", "MP3 Audio (ID3)", "audio", ("mp3",), False),
    (b"fLaC", "FLAC Audio", "audio", ("flac",), False),
    (b"OggS", "OGG Media", "audio", ("ogg", "oga", "ogv", "opus"), False),
    (b"\x1a\x45\xdf\xa3", "MKV / WebM Video", "video", ("mkv", "webm"), False),
]

DANGEROUS_EXTS = {"exe", "dll", "bat", "cmd", "ps1", "vbs", "js", "apk", "sh", "elf", "so", "msi", "jar", "reg"}
DECOY_EXTS = {"pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "jpg", "jpeg", "png", "gif", "mp3", "mp4", "zip", "rar"}

SCRIPT_PATTERNS = [
    ("powershell/base64 loader", re.compile(rb"(invoke-expression|frombase64string|encodedcommand)", re.I)),
    ("curl/wget pipe shell", re.compile(rb"(curl|wget)[^\n]{0,120}\|\s*(sh|bash|zsh)", re.I)),
    ("chmod +x", re.compile(rb"chmod\s+\+x", re.I)),
    ("Runtime.exec", re.compile(rb"Runtime\.getRuntime\(\)\.exec")),
    ("su escalation", re.compile(rb"/system/(x?bin)/su")),
]


def shannon_entropy_from_counts(counts: Counter, total: int) -> float:
    if total == 0:
        return 0.0
    return -sum((c / total) * math.log2(c / total) for c in counts.values())


def analyze_file(
    target: str,
    compute_md5: bool = True,
    compute_sha1: bool = True,
    chunk_size: int = 2 * 1024 * 1024,
    progress_cb: Optional[Callable[[int, int], None]] = None,
) -> Dict[str, Any]:
    meta = get_file_metadata(target)
    name = str(meta["name"])
    declared_size = int(meta["size"])
    ext = name.rsplit(".", 1)[1].lower() if "." in name and not name.startswith(".") else ""
    is_hidden = name.startswith(".") and len(name) > 1
    parts = name.lower().split(".")
    is_double_ext = len(parts) >= 3 and parts[-1] in DANGEROUS_EXTS and parts[-2] in DECOY_EXTS

    h_sha256 = hashlib.sha256()
    h_sha1 = hashlib.sha1() if compute_sha1 else None
    h_md5 = hashlib.md5() if compute_md5 else None

    header = bytearray()
    tail = bytearray()
    counts: Counter = Counter()
    sampled_bytes = 0
    max_entropy_bytes = 4 * 1024 * 1024
    total_read = 0

    for chunk in iter_file_chunks(target, chunk_size=chunk_size):
        h_sha256.update(chunk)
        if h_sha1:
            h_sha1.update(chunk)
        if h_md5:
            h_md5.update(chunk)

        if len(header) < 65536:
            header.extend(chunk[: 65536 - len(header)])

        if len(chunk) >= 65536:
            tail = bytearray(chunk[-65536:])
        else:
            tail.extend(chunk)
            if len(tail) > 65536:
                del tail[:-65536]

        if sampled_bytes < max_entropy_bytes:
            take = chunk[: max_entropy_bytes - sampled_bytes]
            counts.update(take)
            sampled_bytes += len(take)

        total_read += len(chunk)
        if progress_cb:
            progress_cb(total_read, declared_size or total_read)

    header_bytes = bytes(header)
    tail_bytes = bytes(tail)
    size = total_read or declared_size

    detected_type = "Unknown Binary"
    category = "binary"
    valid_exts: Tuple[str, ...] = ()
    is_exec = False
    is_apk = False

    if header_bytes.startswith(b"RIFF") and len(header_bytes) >= 12:
        tag = header_bytes[8:12]
        if tag == b"WEBP":
            detected_type, category, valid_exts = "WebP Image", "image", ("webp",)
        elif tag == b"WAVE":
            detected_type, category, valid_exts = "WAV Audio", "audio", ("wav",)
        elif tag == b"AVI ":
            detected_type, category, valid_exts = "AVI Video", "video", ("avi",)
    elif len(header_bytes) >= 12 and header_bytes[4:8] == b"ftyp":
        brand = header_bytes[8:12].decode("ascii", errors="ignore").strip()
        detected_type = f"ISO Media ({brand or 'mp4'})"
        category = "audio" if brand in ("M4A", "M4B", "M4P") else "video"
        valid_exts = ("mp4", "m4a", "m4v", "mov", "3gp", "heic", "heif", "avif")
    else:
        for magic, label, cat, exts, exec_flag in SIGNATURES:
            if header_bytes.startswith(magic):
                detected_type, category, valid_exts, is_exec = label, cat, exts, exec_flag
                break

    if header_bytes.startswith(b"PK\x03\x04"):
        combined = header_bytes + tail_bytes
        if b"AndroidManifest.xml" in combined and b"classes.dex" in combined:
            detected_type = "Android Package (APK)"
            valid_exts = ("apk", "xapk")
            is_apk = True

    if detected_type == "Unknown Binary" and header_bytes.startswith(b"#!"):
        detected_type = "Shell / Script (Shebang)"
        category = "script"
        valid_exts = ("sh", "py", "bash", "pl", "rb", "js")
        is_exec = True

    if detected_type == "Unknown Binary" and size == 0:
        detected_type = "Empty File (0 bytes)"

    tokens = [label for label, rx in SCRIPT_PATTERNS if rx.search(header_bytes)]
    entropy = shannon_entropy_from_counts(counts, sampled_bytes)
    ext_matches: bool | None = (ext in valid_exts) if valid_exts and ext else None

    risk_level, risk_score, indicators = evaluate_risk(
        file_name=name,
        size=size,
        declared_ext=ext,
        detected_type=detected_type,
        detected_category=category,
        extension_matches=ext_matches,
        is_double_extension=is_double_ext,
        is_hidden=is_hidden,
        entropy=entropy,
        suspicious_tokens=tokens,
        is_executable=is_exec,
        is_apk=is_apk,
    )

    return {
        "name": name,
        "path": str(meta["path"]),
        "size": size,
        "last_modified": float(meta["last_modified"]),
        "extension": ext,
        "mime_type": mimetypes.guess_type(name)[0] or "application/octet-stream",
        "detected_type": detected_type,
        "category": category,
        "extension_matches": ext_matches,
        "header_hex": " ".join(f"{b:02X}" for b in header_bytes[:32]),
        "entropy": round(entropy, 3),
        "sha256": h_sha256.hexdigest(),
        "sha1": h_sha1.hexdigest() if h_sha1 else "",
        "md5": h_md5.hexdigest() if h_md5 else "",
        "risk_level": risk_level,
        "risk_score": risk_score,
        "indicators": indicators,
    }
