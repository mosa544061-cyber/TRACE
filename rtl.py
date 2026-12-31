"""Arabic text shaping & RTL helper for Kivy/KivyMD labels and PDF export."""
from __future__ import annotations
from pathlib import Path

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    _HAS_AR = True
except Exception:
    _HAS_AR = False

ARABIC_FONT_PATH = Path(__file__).resolve().parent.parent / "assets" / "fonts" / "Cairo-Regular.ttf"


def has_arabic_chars(text: str) -> bool:
    return any("\u0600" <= ch <= "\u06ff" or "\u0750" <= ch <= "\u077f" for ch in text)


def ar(text: str) -> str:
    """Reshape Arabic letters for Kivy rendering when optional dependencies are available."""
    if not text or not _HAS_AR or not has_arabic_chars(text):
        return text
    try:
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text


def get_arabic_font_path() -> str | None:
    return str(ARABIC_FONT_PATH) if ARABIC_FONT_PATH.is_file() else None
