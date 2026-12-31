from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivy.metrics import dp
from kivy.utils import get_color_from_hex

from config import PALETTE
from utils.rtl import ar, get_arabic_font_path


class StatCard(MDCard):
    """KPI counter card displaying real forensic scan statistics."""

    def __init__(self, title: str, value: str = "0", accent_hex: str = PALETTE["cyan"], **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding = dp(14)
        self.spacing = dp(4)
        self.radius = [dp(16)]
        self.md_bg_color = get_color_from_hex(PALETTE["surface"])
        self.elevation = 1

        font_path = get_arabic_font_path()
        label_kwargs = {"font_name": font_path} if font_path else {}

        self.title_lbl = MDLabel(
            text=ar(title),
            font_style="Caption",
            theme_text_color="Secondary",
            **label_kwargs,
        )
        self.value_lbl = MDLabel(
            text=value,
            font_style="H5",
            theme_text_color="Custom",
            text_color=get_color_from_hex(accent_hex),
        )
        self.add_widget(self.title_lbl)
        self.add_widget(self.value_lbl)

    def update(self, title: str, value: str) -> None:
        self.title_lbl.text = ar(title)
        self.value_lbl.text = value
