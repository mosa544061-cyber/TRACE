from kivymd.uix.button import MDRaisedButton
from kivy.metrics import dp
from kivy.utils import get_color_from_hex

from config import PALETTE
from utils.rtl import ar, get_arabic_font_path


class TraceActionButton(MDRaisedButton):
    """Consistent rounded high-contrast action button for TRACE."""

    def __init__(
        self,
        text: str,
        bg_hex: str = PALETTE["purple"],
        text_hex: str = PALETTE["text_primary"],
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.text = ar(text)
        font_path = get_arabic_font_path()
        if font_path:
            self.font_name = font_path
        self.md_bg_color = get_color_from_hex(bg_hex)
        self.text_color = get_color_from_hex(text_hex)
        self.elevation = 2
        self.size_hint_y = None
        self.height = dp(50)
        self.radius = [dp(14)]
        self.font_size = dp(13)
