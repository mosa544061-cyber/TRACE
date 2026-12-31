import json
from datetime import datetime
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.screen import MDScreen
from kivy.metrics import dp
from reportlab.pdfgen import canvas

from android_compat import get_reports_directory
from config import APP_NAME, DEVELOPER, VERSION, PALETTE, format_bytes
from core.duplicate import count_duplicate_files, find_duplicates
from widgets.buttons import TraceActionButton


class ReportsScreen(MDScreen):
    """Exports real offline JSON and multi-page PDF reports to Scoped-Storage-safe folder."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = MDBoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
        self.status_lbl = MDLabel(text="Export JSON or PDF report locally (no internet upload).")
        root.add_widget(self.status_lbl)
        root.add_widget(TraceActionButton("EXPORT JSON", PALETTE["purple"], on_release=self.export_json))
        root.add_widget(TraceActionButton("EXPORT PDF", PALETTE["neon_green"], PALETTE["bg_navy"], on_release=self.export_pdf))
        root.add_widget(TraceActionButton("BACK", PALETTE["surface_alt"], on_release=lambda *_: MDApp.get_running_app().go_to("dashboard")))
        self.add_widget(root)

    def export_json(self, *_):
        app = MDApp.get_running_app()
        if not app.last_results:
            self.status_lbl.text = "No scan results to export. Run SCAN FILES first."
            return
        try:
            out_dir = get_reports_directory(app.user_data_dir)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            out = out_dir / f"TRACE_Report_{stamp}.json"
            dups = find_duplicates(app.last_results)
            payload = {
                "tool": f"{APP_NAME} — Digital Forensics & File Integrity Analyzer",
                "developer": DEVELOPER,
                "version": VERSION,
                "generated_at": datetime.now().isoformat(),
                "summary": {
                    "total_files": len(app.last_results),
                    "total_bytes": sum(r["size"] for r in app.last_results),
                    "low_risk": sum(1 for r in app.last_results if r["risk_level"] == "LOW"),
                    "medium_risk": sum(1 for r in app.last_results if r["risk_level"] == "MEDIUM"),
                    "high_risk": sum(1 for r in app.last_results if r["risk_level"] == "HIGH"),
                    "duplicate_files": count_duplicate_files(dups),
                },
                "files": app.last_results,
                "duplicates": dups,
            }
            out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
            self.status_lbl.text = f"Saved JSON report:\n{out}"
        except Exception as exc:
            self.status_lbl.text = f"Export error: {exc}"

    def export_pdf(self, *_):
        app = MDApp.get_running_app()
        if not app.last_results:
            self.status_lbl.text = "No scan results to export. Run SCAN FILES first."
            return
        try:
            out_dir = get_reports_directory(app.user_data_dir)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            out = out_dir / f"TRACE_Report_{stamp}.pdf"
            c = canvas.Canvas(str(out))
            c.setTitle(f"{APP_NAME} Forensic Report")
            c.setFont("Helvetica-Bold", 15)
            c.drawString(40, 800, f"{APP_NAME} - Digital Forensics & File Integrity Report")
            c.setFont("Helvetica", 10)
            c.drawString(40, 780, f"Developed by {DEVELOPER} | Version: {VERSION} | {datetime.now().strftime('%Y-%m-%d %H:%M')}")
            c.drawString(40, 764, f"Files scanned: {len(app.last_results)}")
            y = 736
            for rec in app.last_results:
                if y < 60:
                    c.showPage()
                    c.setFont("Helvetica", 9)
                    y = 800
                line = f"[{rec['risk_level']}] {rec['name'][:34]} | {format_bytes(rec['size'])} | {rec['sha256'][:20]}..."
                c.setFont("Helvetica", 9)
                c.drawString(40, y, line)
                y -= 16
            c.save()
            self.status_lbl.text = f"Saved PDF report:\n{out}"
        except Exception as exc:
            self.status_lbl.text = f"PDF error: {exc}"
