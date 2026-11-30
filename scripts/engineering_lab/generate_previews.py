"""
Multi-Viewport Dark/Light Browser Preview & Single-Play Verification Generator.

Renders README.md (and backup/v7-README.md for Before/After comparison) in real
headless Microsoft Edge across 1440px (dark + light), 1024px, 768px, and 390px
viewports, captures Contribution City / Knowledge Graph / Activity previews, tests
hero single-play freeze (`post_stop_mae == 0`), and saves contact sheets to
assets/engineering-lab/previews/.
"""

from __future__ import annotations

import base64
import functools
import http.server
import json
import shutil
import socketserver
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import markdown
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from scripts.luminous_voxel.validate_output import _MinimalCDPClient, _find_edge_or_chrome
from . import PREVIEWS_DIR, ROOT_DIR, ensure_lab_dirs


def _md_to_html(md_text: str, mode: str) -> str:
    body = markdown.markdown(md_text, extensions=["tables", "fenced_code"])
    if mode == "dark":
        bg, fg, card, brd, link = "#0d1117", "#e6edf3", "#161b22", "#30363d", "#58a6ff"
    else:
        bg, fg, card, brd, link = "#ffffff", "#1f2328", "#f6f8fa", "#d0d7de", "#0969da"
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="color-scheme" content="{mode}">
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; padding: 28px 16px; background: {bg}; color: {fg}; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; line-height: 1.55; }}
  .markdown-body {{ max-width: 960px; margin: 0 auto; border: 1px solid {brd}; border-radius: 8px; padding: 28px; background: {bg}; }}
  img {{ max-width: 100%; height: auto; }}
  a {{ color: {link}; text-decoration: none; }}
  blockquote {{ margin: 0 0 14px 0; padding: 4px 14px; border-left: 3px solid {brd}; color: {fg}; opacity: 0.88; }}
  table {{ width: 100%; border-collapse: collapse; margin: 12px 0; }}
  th, td {{ border: 1px solid {brd}; padding: 8px 10px; text-align: left; vertical-align: top; }}
  th {{ background: {card}; }}
  details {{ margin: 8px 0; padding: 8px 12px; border: 1px solid {brd}; border-radius: 6px; background: {card}; }}
  summary {{ cursor: pointer; font-weight: 600; }}
  hr {{ border: 0; border-top: 1px solid {brd}; margin: 22px 0; }}
  code {{ background: {card}; padding: 2px 5px; border-radius: 4px; font-size: 88%; }}
</style>
</head>
<body>
<article class="markdown-body">{body}</article>
</body>
</html>"""


def generate_all_previews() -> dict:
    ensure_lab_dirs()
    readme_txt = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
    v7_txt = (ROOT_DIR / "backup" / "v7-README.md").read_text(encoding="utf-8")

    routes = {
        "/__preview_dark.html": _md_to_html(readme_txt, "dark").encode("utf-8"),
        "/__preview_light.html": _md_to_html(readme_txt, "light").encode("utf-8"),
        "/__before_v7.html": _md_to_html(v7_txt, "dark").encode("utf-8"),
        "/__hero_test.html": b'<!DOCTYPE html><html><body style="margin:0;background:#0a0d12;"><img src="/assets/engineering-lab/hero/hero-global-identity-dark.gif" width="960" height="350"></body></html>',
        "/__svg_dark.html": b'<!DOCTYPE html><html><body style="margin:0;background:#0a0d12;padding:24px;display:flex;flex-direction:column;gap:20px;"><img src="/assets/engineering-lab/contributions/contribution-city-dark.svg" width="960"><img src="/assets/engineering-lab/knowledge/knowledge-graph-dark.svg" width="960"><img src="/assets/engineering-lab/analytics/activity-dark.svg" width="960"><img src="/assets/engineering-lab/analytics/timeline-dark.svg" width="960"></body></html>',
    }

    class _Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def do_GET(self):
            clean = self.path.split("?", 1)[0]
            if clean in routes:
                b = routes[clean]
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
                return
            super().do_GET()

    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(_Handler, directory=str(ROOT_DIR)))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    edge = _find_edge_or_chrome()
    prof = Path(r"C:\Users\Rajath Nayak\.gemini\antigravity\brain\499dee26-5691-4d72-b477-1eb225546ab7\scratch\edge_prev_prof")
    shutil.rmtree(prof, ignore_errors=True)
    prof.mkdir(parents=True, exist_ok=True)
    cdp_port = 9251
    proc = subprocess.Popen(
        [edge, "--headless=new", "--remote-allow-origins=*", f"--remote-debugging-port={cdp_port}", f"--user-data-dir={prof}", "--window-size=1440,900", "--no-first-run", "--no-default-browser-check", "about:blank"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    cdp = None
    try:
        ws_url = None
        for _ in range(40):
            try:
                pages = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{cdp_port}/json", timeout=1.0).read())
                for pg in pages:
                    if pg.get("type") == "page" and "webSocketDebuggerUrl" in pg:
                        ws_url = pg["webSocketDebuggerUrl"]
                        break
                if ws_url:
                    break
            except Exception:
                time.sleep(0.2)
        assert ws_url
        cdp = _MinimalCDPClient(ws_url)
        cdp.call("Page.enable")
        cdp.call("Emulation.enable") if False else None

        def capture(route: str, width: int, height: int, scheme: str, wait_s: float, out_name: str, full_page: bool = False) -> Path:
            cdp.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": width <= 480})
            cdp.call("Emulation.setEmulatedMedia", {"media": "screen", "features": [{"name": "prefers-color-scheme", "value": scheme}]})
            cdp.call("Page.navigate", {"url": f"http://127.0.0.1:{port}{route}?ts={time.monotonic_ns()}"})
            time.sleep(wait_s)
            params: dict = {"format": "png"}
            if full_page:
                # Capture full tall desktop/mobile preview cleanly
                metrics = cdp.call("Page.getLayoutMetrics")
                content_h = min(int(metrics.get("contentSize", {}).get("height", height)), 5200)
                cdp.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": content_h, "deviceScaleFactor": 1, "mobile": width <= 480})
                time.sleep(0.3)
            res = cdp.call("Page.captureScreenshot", params)
            p = PREVIEWS_DIR / out_name
            p.write_bytes(base64.b64decode(res["data"]))
            return p

        # 1. Desktop Dark 1440 (wait ~10.8s for 10.0s global identity single-play) & Desktop Light 1440 & 1024 & 768 & Mobile 390
        p_d_1440 = capture("/__preview_dark.html", 1440, 900, "dark", 10.8, "desktop-dark-1440.png", full_page=True)
        p_l_1440 = capture("/__preview_light.html", 1440, 900, "light", 10.8, "desktop-light-1440.png", full_page=True)
        capture("/__preview_dark.html", 1024, 900, "dark", 10.6, "laptop-dark-1024.png", full_page=False)
        capture("/__preview_dark.html", 768, 900, "dark", 10.6, "tablet-dark-768.png", full_page=False)
        capture("/__preview_dark.html", 390, 844, "dark", 10.6, "mobile-dark-390.png", full_page=True)

        # 2. Vector SVG full showcase (Contribution City, Knowledge Graph, Activity, Timeline)
        capture("/__svg_dark.html", 1040, 1620, "dark", 1.5, "svgs-dark-sheet.png", full_page=False)

        # 3. Single-play hero freeze verification (2.4s vs 11.0s vs 13.2s)
        cdp.call("Emulation.setDeviceMetricsOverride", {"width": 1000, "height": 420, "deviceScaleFactor": 1, "mobile": False})
        cdp.call("Emulation.setEmulatedMedia", {"media": "screen", "features": [{"name": "prefers-color-scheme", "value": "dark"}]})
        cdp.call("Page.navigate", {"url": f"http://127.0.0.1:{port}/__hero_test.html?ts={time.monotonic_ns()}"})
        t0 = time.monotonic()
        time.sleep(2.4)
        s1 = base64.b64decode(cdp.call("Page.captureScreenshot", {"format": "png"})["data"])
        rem = 11.0 - (time.monotonic() - t0)
        if rem > 0:
            time.sleep(rem)
        s2 = base64.b64decode(cdp.call("Page.captureScreenshot", {"format": "png"})["data"])
        time.sleep(2.2)
        s3 = base64.b64decode(cdp.call("Page.captureScreenshot", {"format": "png"})["data"])
        (PREVIEWS_DIR / "_h1.png").write_bytes(s1)
        (PREVIEWS_DIR / "_h2.png").write_bytes(s2)
        (PREVIEWS_DIR / "_h3.png").write_bytes(s3)
        im1 = np.asarray(Image.open(PREVIEWS_DIR / "_h1.png").convert("RGB"), dtype=np.float32)
        im2 = np.asarray(Image.open(PREVIEWS_DIR / "_h2.png").convert("RGB"), dtype=np.float32)
        im3 = np.asarray(Image.open(PREVIEWS_DIR / "_h3.png").convert("RGB"), dtype=np.float32)
        hero_motion_mae = float(np.mean(np.abs(im2 - im1)))
        hero_post_stop_mae = float(np.mean(np.abs(im3 - im2)))
        (PREVIEWS_DIR / "_h1.png").unlink()
        (PREVIEWS_DIR / "_h2.png").unlink()
        (PREVIEWS_DIR / "_h3.png").unlink()

        # 4. Before-and-After comparison (top 1100px of V7 vs new Engineering Lab 1440px Dark)
        p_bef = capture("/__before_v7.html", 1440, 960, "dark", 2.0, "_before_tmp.png", full_page=False)
        im_bef = Image.open(p_bef).convert("RGB").crop((0, 0, 1440, 900)).resize((720, 450), Image.Resampling.LANCZOS)
        im_aft = Image.open(p_d_1440).convert("RGB").crop((0, 0, 1440, 900)).resize((720, 450), Image.Resampling.LANCZOS)
        p_bef.unlink()
        sheet = Image.new("RGB", (1470, 510), (10, 13, 18))
        dr = ImageDraw.Draw(sheet)
        sheet.paste(im_bef, (10, 48))
        sheet.paste(im_aft, (740, 48))
        f_lbl = ImageFont.load_default()
        dr.text((16, 16), "BEFORE (Previous Profile V7 Snapshot)", fill=(160, 172, 186), font=f_lbl)
        dr.text((746, 16), "AFTER (RAJATH / ENGINEERING LAB - Redesign Branch)", fill=(94, 234, 212), font=f_lbl)
        sheet.save(PREVIEWS_DIR / "before-vs-after.png", format="PNG", optimize=True)

        assert hero_post_stop_mae == 0.0, f"Hero GIF did not freeze at completion! MAE={hero_post_stop_mae}"
        assert hero_motion_mae > 0.5, f"Hero GIF had insufficient motion! MAE={hero_motion_mae}"
        print(f"[PREVIEWS] Captured desktop-dark-1440, desktop-light-1440, laptop-1024, tablet-768, mobile-390, svgs-sheet, before-vs-after | hero_motion_mae={hero_motion_mae:.2f} | hero_post_stop_mae={hero_post_stop_mae:.4f}")
    finally:
        if cdp:
            cdp.close()
        proc.terminate()
        proc.wait(timeout=5)
        httpd.shutdown()
        httpd.server_close()

    return {"hero_motion_mae": hero_motion_mae, "hero_post_stop_mae": hero_post_stop_mae}


if __name__ == "__main__":
    generate_all_previews()
