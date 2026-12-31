"""Streaming cryptographic hash engine (MD5, SHA-1, SHA-256) using hashlib.
Compatible with Android SAF content:// URIs and large files.
"""
from __future__ import annotations
import hashlib
from typing import Callable, Dict, Optional

from android_compat import iter_file_chunks
from config import CHUNK_SIZE_BYTES


def compute_file_hashes(
    target: str,
    chunk_size: int = CHUNK_SIZE_BYTES,
    compute_md5: bool = True,
    compute_sha1: bool = True,
    progress_cb: Optional[Callable[[int, int], None]] = None,
    total_size: int = 0,
) -> Dict[str, str]:
    h_sha256 = hashlib.sha256()
    h_sha1 = hashlib.sha1() if compute_sha1 else None
    h_md5 = hashlib.md5() if compute_md5 else None
    read_bytes = 0

    for chunk in iter_file_chunks(target, chunk_size=chunk_size):
        h_sha256.update(chunk)
        if h_sha1:
            h_sha1.update(chunk)
        if h_md5:
            h_md5.update(chunk)
        read_bytes += len(chunk)
        if progress_cb:
            progress_cb(read_bytes, total_size)

    return {
        "sha256": h_sha256.hexdigest(),
        "sha1": h_sha1.hexdigest() if h_sha1 else "",
        "md5": h_md5.hexdigest() if h_md5 else "",
    }


def compute_text_hashes(text: str) -> Dict[str, str]:
    data = text.encode("utf-8")
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "sha1": hashlib.sha1(data).hexdigest(),
        "md5": hashlib.md5(data).hexdigest(),
    }
