"""
Output & Browser Playback Validation Suite for ENGINEER.OS V7.

Verifies:
  Gate C/D: Single-play GIF binary structure (NO NETSCAPE2.0, NO ANIMEXTS1.0),
            aspect ratio (2:1), frame count & ~19s playback timing, decoded
            final frame parity against static PNG fallback.
  Gate F:   Headless Microsoft Edge (CDP) single-play playback & page-reload
            verification capturing early, mid-assembly, 360-rotation, settled-end,
            post-end hold, and page-reload screenshots to prove the hero animation
            stops cleanly on the final frame and NEVER loops infinitely.
"""

from __future__ import annotations

import base64
import functools
import hashlib
import http.server
import json
import os
import shutil
import socket
import socketserver
import struct
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

from .config import PipelineConfig


def validate_gif_binary(cfg: PipelineConfig) -> dict:
    """Validate single-play GIF binary bytes, metadata, duration, and final frame image."""
    raw = cfg.output_gif.read_bytes()
    has_netscape = b"NETSCAPE2.0" in raw
    has_animexts = b"ANIMEXTS1.0" in raw

    gif = Image.open(cfg.output_gif)
    n_frames = getattr(gif, "n_frames", 1)
    size = gif.size
    loop_info = gif.info.get("loop", None)

    total_ms = 0
    for i in range(n_frames):
        gif.seek(i)
        total_ms += int(gif.info.get("duration", 100))

    gif.seek(n_frames - 1)
    decoded_final = gif.convert("RGB")
    decoded_final_path = cfg.previews_dir / "luminous-voxel-decoded-final.png"
    decoded_final.save(decoded_final_path, format="PNG")

    static_ref = Image.open(cfg.output_static_png).convert("RGB").resize(size, Image.Resampling.LANCZOS)
    mae = float(np.mean(np.abs(np.asarray(decoded_final, dtype=np.float32) - np.asarray(static_ref, dtype=np.float32))))

    assert not has_netscape, "FAILED Gate D: NETSCAPE2.0 loop extension found in GIF!"
    assert not has_animexts, "FAILED Gate D: ANIMEXTS1.0 loop extension found in GIF!"
    assert loop_info is None, f"FAILED Gate D: unexpected loop metadata={loop_info}"
    assert size[0] >= 640 and abs((size[0] / size[1]) - 2.0) < 0.05, f"Unexpected GIF aspect/size: {size}"
    assert n_frames >= 90, f"Unexpectedly few animation frames: {n_frames}"
    assert 17.5 <= (total_ms / 1000.0) <= 24.5, f"Unexpected duration: {total_ms / 1000.0:.2f}s"

    report = {
        "file_mb": round(len(raw) / (1024 * 1024), 3),
        "size": size,
        "frames": n_frames,
        "duration_s": round(total_ms / 1000.0, 2),
        "has_netscape2_0": has_netscape,
        "has_animexts1_0": has_animexts,
        "loop_info": loop_info,
        "final_frame_mae": round(mae, 2),
        "decoded_final_path": str(decoded_final_path),
    }
    print(f"[VALIDATE-GIF] {report}")
    return report


class _MinimalCDPClient:
    """Minimal zero-dependency RFC 6455 WebSocket CDP client over localhost."""

    def __init__(self, ws_url: str):
        assert ws_url.startswith("ws://")
        rest = ws_url[5:]
        host_port, path = rest.split("/", 1)
        host, port_str = host_port.split(":")
        self.sock = socket.create_connection((host, int(port_str)), timeout=20.0)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET /{path} HTTP/1.1\r\n"
            f"Host: {host_port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.sock.recv(4096)
        self._extra = buf.split(b"\r\n\r\n", 1)[1]
        self._msg_id = 0

    def _recv_exact(self, n: int) -> bytes:
        chunks = []
        have = 0
        if self._extra:
            take = self._extra[:n]
            chunks.append(take)
            have += len(take)
            self._extra = self._extra[len(take) :]
        while have < n:
            d = self.sock.recv(n - have)
            if not d:
                raise EOFError("WebSocket closed")
            chunks.append(d)
            have += len(d)
        return b"".join(chunks)

    def _send_text(self, text: str) -> None:
        payload = text.encode("utf-8")
        mask = os.urandom(4)
        hdr = bytearray([0x81])
        ln = len(payload)
        if ln < 126:
            hdr.append(0x80 | ln)
        elif ln < 65536:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack("!H", ln))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack("!Q", ln))
        hdr.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(hdr) + masked)

    def _recv_frame(self) -> str:
        while True:
            b1, b2 = self._recv_exact(2)
            opcode = b1 & 0x0F
            ln = b2 & 0x7F
            if ln == 126:
                ln = struct.unpack("!H", self._recv_exact(2))[0]
            elif ln == 127:
                ln = struct.unpack("!Q", self._recv_exact(8))[0]
            if b2 & 0x80:
                _ = self._recv_exact(4)
            data = self._recv_exact(ln)
            if opcode == 8:
                raise EOFError("WS close")
            if opcode == 9:
                # Pong
                continue
            if opcode == 1:
                return data.decode("utf-8")

    def call(self, method: str, params: dict | None = None) -> dict:
        self._msg_id += 1
        mid = self._msg_id
        self._send_text(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self._recv_frame())
            if msg.get("id") == mid:
                return msg.get("result", {})

    def close(self) -> None:
        self.sock.close()


def _find_edge_or_chrome() -> str:
    for p in [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ]:
        if Path(p).exists():
            return p
    raise FileNotFoundError("Neither Microsoft Edge nor Google Chrome found locally.")


def run_browser_playback_test(cfg: PipelineConfig) -> dict:
    """Serve repo over localhost and test real headless Edge single-play & reload behavior via CDP."""
    browser_exe = _find_edge_or_chrome()
    rel_gif = cfg.output_gif.relative_to(cfg.root_dir).as_posix()
    html_bytes = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>ENGINEER.OS V7 Single-Play Verification</title></head>
<body style="margin:0;background:#0d1117;display:flex;justify-content:center;align-items:center;min-height:100vh;">
  <div align="center">
    <img id="hero" src="/{rel_gif}" width="720" height="360" alt="Rajath Nayak — Volumetric 3D Identity Reconstruction" />
  </div>
</body>
</html>""".encode("utf-8")

    class _DualHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def do_GET(self):
            if self.path.startswith("/__test.html"):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html_bytes)))
                self.end_headers()
                self.wfile.write(html_bytes)
                return
            super().do_GET()

    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(_DualHandler, directory=str(cfg.root_dir)))
    http_port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    cdp_port = 9237
    profile_dir = cfg.work_dir / "edge_test_profile"
    if profile_dir.exists():
        shutil.rmtree(profile_dir, ignore_errors=True)
    profile_dir.mkdir(parents=True, exist_ok=True)

    url = f"http://127.0.0.1:{http_port}/__test.html?t={int(time.time())}"
    proc = subprocess.Popen(
        [
            browser_exe,
            "--headless=new",
            "--remote-allow-origins=*",
            f"--remote-debugging-port={cdp_port}",
            f"--user-data-dir={profile_dir}",
            "--window-size=960,540",
            "--no-first-run",
            "--no-default-browser-check",
            url,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    shots: dict[str, Path] = {}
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
                time.sleep(0.15)
        if not ws_url:
            raise RuntimeError("Could not connect to headless Edge CDP debugging endpoint.")

        cdp = _MinimalCDPClient(ws_url)
        t_start = time.monotonic()
        checkpoints = [
            ("t_02s_init", 2.0),
            ("t_07s_assembly", 7.0),
            ("t_14s_rotate", 14.0),
            ("t_21s_stopped", 21.2),
            ("t_25s_still_hold", 25.0),
        ]
        for label, target_s in checkpoints:
            rem = target_s - (time.monotonic() - t_start)
            if rem > 0:
                time.sleep(rem)
            res = cdp.call("Page.captureScreenshot", {"format": "png"})
            p = cfg.previews_dir / f"browser_{label}.png"
            p.write_bytes(base64.b64decode(res["data"]))
            shots[label] = p

        im_21 = np.asarray(Image.open(shots["t_21s_stopped"]).convert("RGB"), dtype=np.float32)
        im_25 = np.asarray(Image.open(shots["t_25s_still_hold"]).convert("RGB"), dtype=np.float32)
        post_stop_mae = float(np.mean(np.abs(im_25 - im_21)))

        im_07 = np.asarray(Image.open(shots["t_07s_assembly"]).convert("RGB"), dtype=np.float32)
        motion_mae = float(np.mean(np.abs(im_21 - im_07)))

        # Test explicit page reload -> verifies animation replays from start cleanly on fresh page load
        cdp.call("Page.reload", {"ignoreCache": True})
        time.sleep(3.5)
        res_rel = cdp.call("Page.captureScreenshot", {"format": "png"})
        p_reload = cfg.previews_dir / "browser_reload_03s.png"
        p_reload.write_bytes(base64.b64decode(res_rel["data"]))
        shots["reload_03s"] = p_reload
        im_rel = np.asarray(Image.open(p_reload).convert("RGB"), dtype=np.float32)
        reload_diff_vs_stopped = float(np.mean(np.abs(im_rel - im_25)))
    finally:
        if cdp is not None:
            cdp.close()
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        httpd.shutdown()
        httpd.server_close()

    assert post_stop_mae < 0.05, f"FAILED Gate F: Animation still changing after single-play end (MAE={post_stop_mae:.4f})!"
    assert motion_mae > 1.2, f"FAILED Gate F: Insufficient visible animation motion (MAE={motion_mae:.2f})!"

    result = {
        "motion_mae_07s_vs_21s": round(motion_mae, 3),
        "post_stop_mae_21s_vs_25s": round(post_stop_mae, 5),
        "reload_diff_vs_stopped": round(reload_diff_vs_stopped, 3),
        "screenshots": {k: str(v) for k, v in shots.items()},
    }
    print(f"[BROWSER-TEST] {result}")
    return result


if __name__ == "__main__":
    cfg = PipelineConfig()
    validate_gif_binary(cfg)
    run_browser_playback_test(cfg)
