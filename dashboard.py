from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.gridlayout import MDGridLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView
from kivy.metrics import dp

from config import APP_NAME, DEVELOPER, VERSION, PALETTE, tr
from core.duplicate import count_duplicate_files, find_duplicates
from core.integrity import compare_with_baseline
from utils.rtl import ar
from widgets.buttons import TraceActionButton
from widgets.cards import StatCard
from widgets.charts import RiskDonutChart


class DashboardScreen(MDScreen):
    """Main dashboard with TRACE logo, SKY credit, live counters, donut chart, and 9 action buttons."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        scroll = MDScrollView()
        root = MDBoxLayout(orientation="vertical", padding=dp(16), spacing=dp(14), size_hint_y=None)
        root.bind(minimum_height=root.setter("height"))

        header = MDBoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        header.add_widget(
            TraceActionButton(
                text="MENU",
                bg_hex=PALETTE["surface_alt"],
                size_hint_x=None,
                width=dp(86),
                on_release=lambda *_: MDApp.get_running_app().open_drawer(),
            )
        )
        header.add_widget(
            MDLabel(
                text=f"{APP_NAME}  |  Developed by {DEVELOPER}  v{VERSION}",
                font_style="Subtitle1",
                halign="center",
            )
        )
        root.add_widget(header)

        stats = MDGridLayout(cols=2, spacing=dp(10), size_hint_y=None, height=dp(170))
        self.card_scanned = StatCard("Files Scanned", "0", PALETTE["cyan"])
        self.card_dups = StatCard("Duplicate Files", "0", PALETTE["purple"])
        self.card_changed = StatCard("Changed Hashes", "0", PALETTE["amber"])
        self.card_review = StatCard("Needs Review", "0", PALETTE["neon_green"])
        for card in (self.card_scanned, self.card_dups, self.card_changed, self.card_review):
            stats.add_widget(card)
        root.add_widget(stats)

        self.chart = RiskDonutChart(size_hint_y=None, height=dp(150))
        root.add_widget(self.chart)

        self.chart_caption = MDLabel(
            text="",
            font_style="Caption",
            theme_text_color="Secondary",
            halign="center",
            size_hint_y=None,
            height=dp(24),
        )
        root.add_widget(self.chart_caption)

        grid = MDGridLayout(cols=2, spacing=dp(10), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        actions = [
            ("SCAN FILES", "scanner", PALETTE["purple"], PALETTE["text_primary"]),
            ("HASH GENERATOR", "hash", PALETTE["cyan"], PALETTE["bg_navy"]),
            ("FILE ANALYZER", "analyzer", PALETTE["purple_dark"], PALETTE["text_primary"]),
            ("DUPLICATE FINDER", "duplicates", PALETTE["sky"], PALETTE["bg_navy"]),
            ("INTEGRITY CHECK", "integrity", PALETTE["neon_green"], PALETTE["bg_navy"]),
            ("RISK ANALYZER", "risk", PALETTE["amber"], PALETTE["bg_navy"]),
            ("SCAN HISTORY", "history", PALETTE["surface_alt"], PALETTE["text_primary"]),
            ("REPORTS", "reports", PALETTE["cyan"], PALETTE["bg_navy"]),
            ("SETTINGS", "settings", PALETTE["surface"], PALETTE["text_primary"]),
        ]
        for label, screen_name, bg, fg in actions:
            grid.add_widget(
                TraceActionButton(
                    text=label,
                    bg_hex=bg,
                    text_hex=fg,
                    on_release=lambda _x, target=screen_name: MDApp.get_running_app().go_to(target),
                )
            )
        root.add_widget(grid)

        scroll.add_widget(root)
        self.add_widget(scroll)

    def on_pre_enter(self, *_):
        app = MDApp.get_running_app()
        records = app.last_results
        dups = count_duplicate_files(find_duplicates(records))
        low = sum(1 for r in records if r["risk_level"] == "LOW")
        med = sum(1 for r in records if r["risk_level"] == "MEDIUM")
        high = sum(1 for r in records if r["risk_level"] == "HIGH")

        baselines = app.storage.list_baselines()
        changed = 0
        if baselines and records:
            diff = compare_with_baseline(baselines[0]["entries"], records)
            changed = sum(1 for d in diff if d["status"] == "modified")

        self.card_scanned.update(tr(app.lang, "scanned"), str(len(records)))
        self.card_dups.update(tr(app.lang, "duplicates"), str(dups))
        self.card_changed.update(tr(app.lang, "changed"), str(changed))
        self.card_review.update(tr(app.lang, "review"), str(med + high))
        self.chart.update_counts(low, med, high)
        self.chart_caption.text = ar(f"LOW: {low}  |  MEDIUM: {med}  |  HIGH: {high}")
