from kivy.animation import Animation
from kivy.graphics import Color, Line
from kivy.properties import NumericProperty
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex

from config import PALETTE


class RiskDonutChart(Widget):
    """Lightweight animated donut ring chart showing LOW / MEDIUM / HIGH results."""

    progress = NumericProperty(1.0)

    def __init__(self, low: int = 0, medium: int = 0, high: int = 0, **kwargs):
        super().__init__(**kwargs)
        self.low = low
        self.medium = medium
        self.high = high
        self.bind(pos=self.redraw, size=self.redraw, progress=self.redraw)

    def update_counts(self, low: int, medium: int, high: int) -> None:
        self.low = low
        self.medium = medium
        self.high = high
        self.progress = 0.0
        Animation(progress=1.0, duration=0.45, t="out_cubic").start(self)

    def redraw(self, *_):
        self.canvas.clear()
        total = max(1, self.low + self.medium + self.high)
        cx, cy = self.center_x, self.center_y
        radius = max(16.0, min(self.width, self.height) * 0.36)
        with self.canvas:
            Color(*get_color_from_hex(PALETTE["divider"]))
            Line(circle=(cx, cy, radius), width=11)
            angle = 0.0
            for count, hex_col in (
                (self.low, PALETTE["neon_green"]),
                (self.medium, PALETTE["amber"]),
                (self.high, PALETTE["danger"]),
            ):
                if count <= 0:
                    continue
                span = (count / total) * 360.0 * self.progress
                Color(*get_color_from_hex(hex_col))
                Line(circle=(cx, cy, radius, angle, angle + span), width=11)
                angle += span
