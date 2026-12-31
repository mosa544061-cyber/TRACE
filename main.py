"""TRACE — Digital Forensics & File Integrity Analyzer
Developed by SKY | Version 1.0.0
Unified KivyMD application entry point with Navigation Drawer & all 10 screens.
"""
from __future__ import annotations
from kivymd.app import MDApp
from kivymd.uix.navigationdrawer import (
    MDNavigationDrawer,
    MDNavigationDrawerDivider,
    MDNavigationDrawerHeader,
    MDNavigationDrawerItem,
    MDNavigationDrawerMenu,
    MDNavigationLayout,
)
from kivymd.uix.screenmanager import MDScreenManager
from kivy.core.window import Window

from config import (
    APP_NAME,
    APP_SHORT_TAG,
    CHUNK_SIZE_BYTES,
    DEVELOPER,
    VERSION,
    get_about_block,
    get_db_path,
)
from database.storage import TraceStorage
from screens.analyzer import AnalyzerScreen
from screens.dashboard import DashboardScreen
from screens.duplicates import DuplicatesScreen
from screens.hash import HashScreen
from screens.history import HistoryScreen
from screens.integrity import IntegrityScreen
from screens.reports import ReportsScreen
from screens.risk import RiskScreen
from screens.scanner import ScannerScreen
from screens.settings import SettingsScreen


class TraceApp(MDApp):
    def build(self):
        self.storage = TraceStorage(get_db_path(self.user_data_dir))
        self.lang = self.storage.get_setting("lang", "ar")
        self.compute_md5 = True
        self.compute_sha1 = True
        self.chunk_size_bytes = CHUNK_SIZE_BYTES
        self.last_results = []
        self.selected_record = None

        self.title = f"{APP_NAME} — by {DEVELOPER}"
        self.theme_cls.theme_style = self.storage.get_setting("theme", "Dark")
        self.theme_cls.primary_palette = "DeepPurple"
        self.theme_cls.accent_palette = "Cyan"
        Window.clearcolor = (0.027, 0.043, 0.094, 1)

        nav_layout = MDNavigationLayout()

        self.sm = MDScreenManager()
        self.sm.add_widget(DashboardScreen(name="dashboard"))
        self.sm.add_widget(ScannerScreen(name="scanner"))
        self.sm.add_widget(AnalyzerScreen(name="analyzer"))
        self.sm.add_widget(HashScreen(name="hash"))
        self.sm.add_widget(DuplicatesScreen(name="duplicates"))
        self.sm.add_widget(IntegrityScreen(name="integrity"))
        self.sm.add_widget(RiskScreen(name="risk"))
        self.sm.add_widget(HistoryScreen(name="history"))
        self.sm.add_widget(ReportsScreen(name="reports"))
        self.sm.add_widget(SettingsScreen(name="settings"))

        self.drawer = MDNavigationDrawer(radius=(0, 16, 16, 0))
        menu = MDNavigationDrawerMenu()
        menu.add_widget(
            MDNavigationDrawerHeader(
                title=APP_NAME,
                text=f"{APP_SHORT_TAG} · by {DEVELOPER} v{VERSION}",
                spacing="4dp",
                padding=("12dp", 0, 0, "24dp"),
            )
        )
        menu.add_widget(MDNavigationDrawerDivider())

        entries = [
            ("Dashboard", "dashboard"),
            ("Scan Files", "scanner"),
            ("Hash Generator", "hash"),
            ("File Analyzer", "analyzer"),
            ("Duplicate Finder", "duplicates"),
            ("Integrity Check", "integrity"),
            ("Risk Analyzer", "risk"),
            ("Scan History", "history"),
            ("Reports (JSON / PDF)", "reports"),
            ("Settings & About", "settings"),
        ]
        for label, screen_name in entries:
            item = MDNavigationDrawerItem(text=label)
            item.bind(on_release=lambda _x, s=screen_name: self._drawer_navigate(s))
            menu.add_widget(item)

        menu.add_widget(MDNavigationDrawerDivider())
        menu.add_widget(
            MDNavigationDrawerItem(
                text=f"{APP_NAME} · {DEVELOPER} · v{VERSION}",
                on_release=lambda *_: self._drawer_navigate("settings"),
            )
        )
        self.drawer.add_widget(menu)

        nav_layout.add_widget(self.sm)
        nav_layout.add_widget(self.drawer)
        return nav_layout

    def open_drawer(self) -> None:
        self.drawer.set_state("open")

    def _drawer_navigate(self, screen_name: str) -> None:
        self.drawer.set_state("close")
        self.go_to(screen_name)

    def go_to(self, screen_name: str) -> None:
        self.sm.current = screen_name

    def get_about_text(self) -> str:
        return get_about_block()


if __name__ == "__main__":
    TraceApp().run()
