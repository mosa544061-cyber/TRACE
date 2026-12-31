"""TRACE — Digital Forensics & File Integrity Analyzer
Developed by SKY | Version 1.0.0
Shared constants, palette, localization, and formatting helpers.
"""
from __future__ import annotations
from pathlib import Path

APP_NAME = "TRACE"
APP_SUBTITLE = "Digital Forensics & File Integrity Analyzer"
APP_SHORT_TAG = "Digital Forensics Tool"
DEVELOPER = "SKY"
VERSION = "1.0.0"

PALETTE = {
    "bg_navy": "#070B18",
    "surface": "#0F172A",
    "surface_alt": "#162040",
    "purple": "#7C3AED",
    "purple_dark": "#5B21B6",
    "cyan": "#06B6D4",
    "sky": "#38BDF8",
    "neon_green": "#10F48B",
    "amber": "#F59E0B",
    "danger": "#EF4444",
    "text_primary": "#F8FAFC",
    "text_muted": "#94A3B8",
    "divider": "#1E293B",
}

CHUNK_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB chunks for large files

STRINGS = {
    "en": {
        "dashboard": "Dashboard",
        "scanned": "Files Scanned",
        "duplicates": "Duplicate Files",
        "changed": "Changed Hashes",
        "review": "Needs Review",
        "scan_files": "SCAN FILES",
        "hash_gen": "HASH GENERATOR",
        "analyzer": "FILE ANALYZER",
        "duplicate_finder": "DUPLICATE FINDER",
        "integrity_check": "INTEGRITY CHECK",
        "risk_analyzer": "RISK ANALYZER",
        "scan_history": "SCAN HISTORY",
        "reports": "REPORTS",
        "settings": "SETTINGS",
        "select_files": "SELECT FILES",
        "select_folder": "SELECT FOLDER",
        "pick_file": "PICK FILE",
        "copy_hash": "COPY HASH",
        "copied": "SHA-256 copied to clipboard.",
        "back": "BACK",
        "menu": "MENU",
        "save_baseline": "SAVE AS BASELINE",
        "export_json": "EXPORT JSON",
        "export_pdf": "EXPORT PDF",
        "toggle_theme": "TOGGLE THEME",
        "toggle_lang": "LANGUAGE: AR / EN",
        "clear_history": "CLEAR LOCAL HISTORY",
        "confirm_clear": "TAP AGAIN TO CONFIRM",
        "privacy_note": "Read-only local scan · No delete · No modify · No execute · No upload",
        "no_data": "No scanned files yet. Tap SCAN FILES to begin.",
        "no_indicators": "No suspicious indicators were detected.",
        "unknown_note": "Unknown formats are treated neutrally and never flagged malicious by default.",
    },
    "ar": {
        "dashboard": "لوحة التحكم",
        "scanned": "الملفات المفحوصة",
        "duplicates": "ملفات مكررة",
        "changed": "تغيرت بصمتها",
        "review": "تحتاج مراجعة",
        "scan_files": "SCAN FILES",
        "hash_gen": "HASH GENERATOR",
        "analyzer": "FILE ANALYZER",
        "duplicate_finder": "DUPLICATE FINDER",
        "integrity_check": "INTEGRITY CHECK",
        "risk_analyzer": "RISK ANALYZER",
        "scan_history": "SCAN HISTORY",
        "reports": "REPORTS",
        "settings": "SETTINGS",
        "select_files": "اختيار ملفات",
        "select_folder": "اختيار مجلد",
        "pick_file": "اختيار ملف",
        "copy_hash": "COPY HASH",
        "copied": "تم نسخ بصمة SHA-256.",
        "back": "رجوع",
        "menu": "القائمة",
        "save_baseline": "حفظ كمرجع سلامة",
        "export_json": "تصدير JSON",
        "export_pdf": "تصدير PDF",
        "toggle_theme": "تبديل المظهر داكن/فاتح",
        "toggle_lang": "اللغة: عربي / EN",
        "clear_history": "مسح السجل المحلي",
        "confirm_clear": "اضغط مرة أخرى للتأكيد",
        "privacy_note": "قراءة فقط محلياً · لا حذف · لا تعديل · لا تنفيذ · لا رفع بيانات",
        "no_data": "لا توجد ملفات مفحوصة بعد. اضغط SCAN FILES للبدء.",
        "no_indicators": "لم يتم اكتشاف مؤشرات اشتباه في هذا الملف.",
        "unknown_note": "التنسيقات غير المعروفة تُعامل بحياد ولا تُصنف كضارة تلقائياً.",
    },
}


def tr(lang: str, key: str) -> str:
    bucket = STRINGS.get(lang, STRINGS["en"])
    return bucket.get(key, STRINGS["en"].get(key, key))


def format_bytes(size: int) -> str:
    val = float(max(0, size))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if val < 1024.0 or unit == "TB":
            return f"{val:.0f} {unit}" if unit == "B" else f"{val:.2f} {unit}"
        val /= 1024.0
    return f"{size} B"


def get_db_path(base_dir: str | Path) -> Path:
    db_dir = Path(base_dir)
    db_dir.mkdir(parents=True, exist_ok=True)
    return db_dir / "trace_forensics.db"


def get_about_block() -> str:
    return f"{APP_NAME}\n{APP_SHORT_TAG}\nDeveloped by {DEVELOPER}\nVersion: {VERSION}"
