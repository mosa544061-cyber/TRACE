from datetime import datetime
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.list import MDList, TwoLineListItem
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView
from kivy.metrics import dp

from config import PALETTE
from widgets.buttons import TraceActionButton


class HistoryScreen(MDScreen):
    """Displays locally persisted SQLite scan sessions."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = MDBoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
        scroll = MDScrollView()
        self.list_view = MDList()
        scroll.add_widget(self.list_view)
        root.add_widget(scroll)
        root.add_widget(TraceActionButton("BACK", PALETTE["surface_alt"], on_release=lambda *_: MDApp.get_running_app().go_to("dashboard")))
        self.add_widget(root)

    def on_pre_enter(self, *_):
        app = MDApp.get_running_app()
        self.list_view.clear_widgets()
        sessions = app.storage.list_sessions()
        if not sessions:
            self.list_view.add_widget(
                TwoLineListItem(text="No scan sessions saved yet.", secondary_text="Complete a scan to save it locally.")
            )
            return
        for s in sessions:
            ts = datetime.fromtimestamp(s["created_at"]).strftime("%Y-%m-%d %H:%M")
            self.list_view.add_widget(
                TwoLineListItem(
                    text=f"#{s['id']} {s['label']} ({s['file_count']} files)",
                    secondary_text=f"{ts} · LOW {s['low_count']} · MED {s['medium_count']} · HIGH {s['high_count']}",
                    on_release=lambda _x, sid=s["id"]: self._load_session(sid),
                )
            )

    def _load_session(self, session_id: int):
        app = MDApp.get_running_app()
        records = app.storage.get_session_records(session_id)
        if records:
            app.last_results = records
            app.selected_record = records[0]
            app.go_to("scanner")
