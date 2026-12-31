"""Explainable forensic risk classifier (LOW / MEDIUM / HIGH).
Unknown file types are treated neutrally and never flagged malicious by default.
"""
from __future__ import annotations
from typing import Dict, List, Tuple

COMPRESSED_CATEGORIES = {"image", "audio", "video", "archive", "font"}
KNOWN_HIGH_ENTROPY_EXTS = {
    "jpg", "jpeg", "png", "webp", "gif", "mp3", "mp4", "m4a", "mov",
    "mkv", "webm", "zip", "gz", "bz2", "xz", "7z", "rar", "apk",
    "docx", "xlsx", "pptx", "pdf", "woff", "woff2", "sqlite", "db",
}


def evaluate_risk(
    file_name: str,
    size: int,
    declared_ext: str,
    detected_type: str,
    detected_category: str,
    extension_matches: bool | None,
    is_double_extension: bool,
    is_hidden: bool,
    entropy: float,
    suspicious_tokens: List[str],
    is_executable: bool,
    is_apk: bool,
) -> Tuple[str, int, List[Dict[str, str]]]:
    indicators: List[Dict[str, str]] = []
    score = 0

    if extension_matches is False:
        if is_executable or is_apk or detected_category == "script":
            indicators.append({
                "code": "EXT_EXEC_MISMATCH",
                "severity": "HIGH",
                "title": "Executable or script disguised under another extension",
                "detail": f"Declared '.{declared_ext or 'none'}' conflicts with real signature: {detected_type}.",
            })
            score += 60
        else:
            indicators.append({
                "code": "EXT_TYPE_MISMATCH",
                "severity": "MEDIUM",
                "title": "Extension does not match file signature",
                "detail": f"Declared '.{declared_ext}' conflicts with detected format: {detected_type}.",
            })
            score += 30

    if is_double_extension:
        indicators.append({
            "code": "DOUBLE_EXTENSION",
            "severity": "HIGH",
            "title": "Suspicious double extension",
            "detail": f"Filename '{file_name}' pairs a benign-looking extension with an executable/script extension.",
        })
        score += 50

    if suspicious_tokens:
        sev = "HIGH" if len(suspicious_tokens) >= 3 else "MEDIUM"
        indicators.append({
            "code": "SCRIPT_PATTERNS",
            "severity": sev,
            "title": "Potentially risky command or loader patterns",
            "detail": "Detected: " + ", ".join(suspicious_tokens[:5]),
        })
        score += 40 if sev == "HIGH" else 20

    if is_apk and extension_matches is not False:
        indicators.append({
            "code": "ANDROID_APK",
            "severity": "LOW",
            "title": "Android application package (APK)",
            "detail": "Confirm the SHA-256 checksum matches a trusted developer before installing.",
        })
        score += 18
    elif is_executable and extension_matches is not False:
        indicators.append({
            "code": "NATIVE_EXECUTABLE",
            "severity": "MEDIUM",
            "title": "Native executable binary",
            "detail": f"Detected {detected_type}. Verify provenance and digital signature.",
        })
        score += 28

    if (
        size >= 4096
        and entropy >= 7.55
        and detected_category not in COMPRESSED_CATEGORIES
        and declared_ext not in KNOWN_HIGH_ENTROPY_EXTS
    ):
        indicators.append({
            "code": "HIGH_ENTROPY_UNEXPECTED",
            "severity": "MEDIUM",
            "title": "Unusually high entropy for file type",
            "detail": f"Entropy {entropy:.2f} bits/byte may indicate encryption, packing, or obfuscation.",
        })
        score += 25

    if is_hidden and (is_executable or is_apk or detected_category == "script"):
        indicators.append({
            "code": "HIDDEN_EXECUTABLE",
            "severity": "MEDIUM",
            "title": "Hidden executable or script dotfile",
            "detail": "Filename begins with '.' while containing runnable binary or script data.",
        })
        score += 22

    if size == 0:
        indicators.append({
            "code": "EMPTY_FILE",
            "severity": "LOW",
            "title": "Empty zero-byte file",
            "detail": "Contains no data; not inherently suspicious.",
        })

    if extension_matches is None and not indicators:
        indicators.append({
            "code": "UNKNOWN_NEUTRAL",
            "severity": "LOW",
            "title": "Unrecognized format — treated neutrally",
            "detail": "No suspicious indicators found. Unknown extensions are not automatically malicious.",
        })

    score = min(100, score)
    if score >= 50 or any(i["severity"] == "HIGH" for i in indicators):
        level = "HIGH"
    elif score >= 22 or any(i["severity"] == "MEDIUM" for i in indicators):
        level = "MEDIUM"
    else:
        level = "LOW"

    return level, score, indicators
