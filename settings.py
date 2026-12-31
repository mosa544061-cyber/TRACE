from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.screen import MDScreen
from kivy.metrics import dp

from config import PALETTE, get_about_block, tr
from utils.rtl import ar
from widgets.buttons import TraceActionButton


class SettingsScreen(MDScreen):
    """Language, Dark/Light theme, hash options, clear local history, and About SKY."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._confirm_clear = False
        root = MDBoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))

        self.about_lbl = MDLabel(text="")
        root.add_widget(self.about_lbl)

        root.add_widget(TraceActionButton("TOGGLE THEME (DARK / LIGHT)", PALETTE["purple"], on_release=self.toggle_theme))
        root.add_widget(TraceActionButton("LANGUAGE: AR / EN", PALETTE["cyan"], PALETTE["bg_navy"], on_release=self.toggle_lang))
        self.clear_btn = TraceActionButton("CLEAR LOCAL HISTORY", PALETTE["danger"], on_release=self.clear_history)
        root.add_widget(self.clear_btn)
        root.add_widget(TraceActionButton("BACK", PALETTE["surface_alt"], on_release=lambda *_: MDApp.get_running_app().go_to("dashboard")))
        self.add_widget(root)

    def on_pre_enter(self, *_):
        self._confirm_clear = False
        app = MDApp.get_running_app()
        self.clear_btn.text = ar(tr(app.lang, "clear_history"))
        self.about_lbl.text = (
            f"{get_about_block()}\n\n"
            f"Theme: {app.theme_cls.theme_style}  |  Language: {app.lang.upper()}\n"
            "Security: Read-only · Offline · No INTERNET permission."
        )

    def toggle_theme(self, *_):
        app = MDApp.get_running_app()
        app.theme_cls.theme_style = "Light" if app.theme_cls.theme_style == "Dark" else "Dark"
        app.storage.set_setting("theme", app.theme_cls.theme_style)
        self.on_pre_enter()

    def toggle_lang(self, *_):
        app = MDApp.get_running_app()
        app.lang = "en" if app.lang == "ar" else "ar"
        app.storage.set_setting("lang", app.lang)
        self.on_pre_enter()

    def clear_history(self, *_):
        app = MDApp.get_running_app()
        if not self._confirm_clear:
            self._confirm_clear = True
            self.clear_btn.text = ar(tr(app.lang, "confirm_clear"))
            return
        app.storage.clear_all_sessions()
        app.last_results = []
        app.selected_record = None
        self._confirm_clear = False
        self.clear_btn.text = "History cleared."
