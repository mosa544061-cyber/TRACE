from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.list import MDList, TwoLineListItem
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView
from kivy.metrics import dp

from config import PALETTE, format_bytes
from core.duplicate import count_duplicate_files, find_duplicates
from widgets.buttons import TraceActionButton


class DuplicatesScreen(MDScreen):
    """Exact SHA-256 duplicate finder (read-only — never deletes originals)."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = MDBoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
        self.summary_lbl = MDLabel(text="", size_hint_y=None, height=dp(44))
        root.add_widget(self.summary_lbl)

        scroll = MDScrollView()
        self.list_view = MDList()
        scroll.add_widget(self.list_view)
        root.add_widget(scroll)

        root.add_widget(TraceActionButton("BACK", PALETTE["surface_alt"], on_release=lambda *_: MDApp.get_running_app().go_to("dashboard")))
        self.add_widget(root)

    def on_pre_enter(self, *_):
        records = MDApp.get_running_app().last_results
        groups = find_duplicates(records)
        extra = count_duplicate_files(groups)
        wasted = sum(g["wasted_bytes"] for g in groups)
        self.summary_lbl.text = (
            f"{len(groups)} duplicate group(s) · {extra} extra file(s) · {format_bytes(wasted)} duplicated"
            if groups
            else "No duplicate SHA-256 hashes detected."
        )
        self.list_view.clear_widgets()
        for grp in groups:
            names = ", ".join(f["name"] for f in grp["files"])
            self.list_view.add_widget(
                TwoLineListItem(
                    text=f"{len(grp['files'])} copies · {format_bytes(grp['size'])} each",
                    secondary_text=f"{names} ({grp['sha256'][:16]}…)",
                    on_release=lambda _x, rec=grp["files"][0]: self._inspect(rec),
                )
            )

    def _inspect(self, rec):
        app = MDApp.get_running_app()
        app.selected_record = rec
        app.go_to("analyzer")
