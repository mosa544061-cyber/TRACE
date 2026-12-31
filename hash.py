import threading
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.screen import MDScreen
from kivymd.uix.textfield import MDTextField
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.metrics import dp

from android_compat import get_file_metadata, open_document_picker, request_storage_permissions
from config import PALETTE, tr
from core.hash_engine import compute_file_hashes, compute_text_hashes
from utils.rtl import ar
from widgets.buttons import TraceActionButton


class HashScreen(MDScreen):
    """Real MD5 / SHA-1 / SHA-256 generator for both files and text strings."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._last_sha256 = ""
        root = MDBoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))

        self.text_field = MDTextField(hint_text="Enter text to hash (or pick a file below)...")
        root.add_widget(self.text_field)

        btn_row = MDBoxLayout(spacing=dp(10), size_hint_y=None, height=dp(52))
        btn_row.add_widget(TraceActionButton("HASH TEXT", PALETTE["purple"], on_release=self.hash_text))
        btn_row.add_widget(TraceActionButton("HASH FILE", PALETTE["cyan"], PALETTE["bg_navy"], on_release=self.pick_file))
        root.add_widget(btn_row)

        self.out_lbl = MDLabel(text="")
        root.add_widget(self.out_lbl)

        self.verify_field = MDTextField(hint_text="Paste expected hash to verify match...")
        self.verify_field.bind(text=lambda *_: self._verify())
        root.add_widget(self.verify_field)

        self.verify_lbl = MDLabel(text="", size_hint_y=None, height=dp(26))
        root.add_widget(self.verify_lbl)

        foot = MDBoxLayout(spacing=dp(10), size_hint_y=None, height=dp(52))
        foot.add_widget(TraceActionButton("COPY HASH", PALETTE["neon_green"], PALETTE["bg_navy"], on_release=self.copy_sha256))
        foot.add_widget(TraceActionButton("BACK", PALETTE["surface_alt"], on_release=lambda *_: MDApp.get_running_app().go_to("dashboard")))
        root.add_widget(foot)
        self.add_widget(root)

    def hash_text(self, *_):
        self._last_hashes = compute_text_hashes(self.text_field.text)
        self._show(self._last_hashes, "Text Input")

    def pick_file(self, *_):
        request_storage_permissions(lambda _ok: open_document_picker(False, self._on_picked))

    def _on_picked(self, selection):
        if not selection:
            return
        self.out_lbl.text = "Hashing file..."
        threading.Thread(target=self._worker, args=(selection[0],), daemon=True).start()

    def _worker(self, target: str):
        app = MDApp.get_running_app()
        try:
            meta = get_file_metadata(target)
            hashes = compute_file_hashes(
                target,
                chunk_size=app.chunk_size_bytes,
                compute_md5=app.compute_md5,
                compute_sha1=app.compute_sha1,
                total_size=int(meta["size"]),
            )
            Clock.schedule_once(lambda *_: self._show(hashes, str(meta["name"])))
        except Exception as exc:
            Clock.schedule_once(lambda *_: setattr(self.out_lbl, "text", f"Error: {exc}"))

    def _show(self, hashes, source_name: str):
        self._last_hashes = hashes
        self._last_sha256 = hashes.get("sha256", "")
        self.out_lbl.text = (
            f"Source: {source_name}\n\n"
            f"MD5:\n{hashes.get('md5') or '—'}\n\n"
            f"SHA-1:\n{hashes.get('sha1') or '—'}\n\n"
            f"SHA-256:\n{hashes.get('sha256') or '—'}"
        )
        self._verify()

    def _verify(self):
        expected = self.verify_field.text.strip().lower()
        hashes = getattr(self, "_last_hashes", None)
        if not expected or not hashes:
            self.verify_lbl.text = ""
            return
        matched = expected in {v.lower() for v in hashes.values() if v}
        self.verify_lbl.text = "MATCH — Checksum verified." if matched else "MISMATCH — Checksum differs!"

    def copy_sha256(self, *_):
        if self._last_sha256:
            Clipboard.copy(self._last_sha256)
            self.verify_lbl.text = ar(tr(MDApp.get_running_app().lang, "copied"))
