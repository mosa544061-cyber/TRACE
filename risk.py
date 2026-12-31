from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.list import MDList, TwoLineListItem
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView
from kivy.metrics import dp

from config import PALETTE, tr
from widgets.buttons import TraceActionButton


class RiskScreen(MDScreen):
    """Explainable LOW / MEDIUM / HIGH risk review list."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = MDBoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
        self.note_lbl = MDLabel(text="", theme_text_color="Secondary", size_hint_y=None, height=dp(44))
        root.add_widget(self.note_lbl)

        scroll = MDScrollView()
        self.list_view = MDList()
        scroll.add_widget(self.list_view)
        root.add_widget(scroll)

        root.add_widget(TraceActionButton("BACK", PALETTE["surface_alt"], on_release=lambda *_: MDApp.get_running_app().go_to("dashboard")))
        self.add_widget(root)

    def on_pre_enter(self, *_):
        app = MDApp.get_running_app()
        self.note_lbl.text = tr(app.lang, "unknown_note")
        self.list_view.clear_widgets()
        ranked = sorted(app.last_results, key=lambda r: r.get("risk_score", 0), reverse=True)
        if not ranked:
            self.list_view.add_widget(TwoLineListItem(text="No scanned files yet.", secondary_text="Run SCAN FILES first."))
            return
        for rec in ranked:
            indicators = rec.get("indicators", [])
            reason = indicators[0]["title"] if indicators else "No suspicious indicators."
            self.list_view.add_widget(
                TwoLineListItem(
                    text=f"[{rec['risk_level']} RISK] {rec['name']}",
                    secondary_text=reason,
                    on_release=lambda _x, r=rec: self._inspect(r),
                )
            )

    def _inspect(self, rec):
        app = MDApp.get_running_app()
        app.selected_record = rec
        app.go_to("analyzer")
