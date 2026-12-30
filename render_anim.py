"""
Render studio-grade 9:16 2D Canvas animation 'SCP-3008 — The Store Is Now Closed'
via Playwright headless Chromium -> PyAV H.264 (CRF 18) / AAC MP4 + 12-beat preview sheet.
"""
import base64
import io
import json
import math
import os
import av
import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_PATH = os.path.join(BASE_DIR, "animation.html")
META_PATH = os.path.join(BASE_DIR, "timing.json")
AUDIO_PATH = os.path.join(BASE_DIR, "final_mix.wav")
OUT_MP4 = os.path.join(BASE_DIR, "scp3008_the_store_is_now_closed.mp4")
OUT_SHEET = os.path.join(BASE_DIR, "preview_frames.jpg")

W, H = 720, 1280
FPS = 30


def main():
    with open(META_PATH) as f:
        meta = json.load(f)

    total_s = meta["video_duration_s"]
    total_frames = int(math.ceil(total_s * FPS))
    print(f"Rendering {total_frames} frames ({total_s:.2f}s @ {FPS}fps, {W}x{H}) -> {OUT_MP4}", flush=True)

    sheet_times = [
        ("s1_entrance", 2.8), ("s2_vanish", 8.8), ("s3_aisle", 16.5), ("s4_staff", 27.5),
        ("s5_fort", 35.0), ("s6_dim", 39.8), ("s6_closed", 41.6), ("s7_chase", 46.8),
        ("s8_dawn", 52.5), ("s8_grid", 57.5), ("s9_exit", 61.5), ("s9_twist", 69.2),
    ]
    sheet_frames = {int(round(ts * FPS)): (sid, ts) for sid, ts in sheet_times}
    captured = {}

    out_c = av.open(OUT_MP4, mode="w")
    v_stream = out_c.add_stream("libx264", rate=FPS)
    v_stream.width = W
    v_stream.height = H
    v_stream.pix_fmt = "yuv420p"
    v_stream.options = {"crf": "18", "preset": "medium", "movflags": "+faststart"}

    a_stream = out_c.add_stream("aac", rate=44100)
    a_stream.bit_rate = 192000

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        page.goto("file://" + HTML_PATH)
        page.evaluate("(m) => window.initAnimation(m)", meta)

        for fi in range(total_frames):
            t = fi / FPS
            b64 = page.evaluate(
                "(t) => { window.renderFrame(t); return document.getElementById('c').toDataURL('image/jpeg', 0.96).slice(23); }",
                t,
            )
            im = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")
            if fi in sheet_frames:
                captured[fi] = im.copy()
            vf = av.VideoFrame.from_ndarray(np.asarray(im, dtype=np.uint8), format="rgb24")
            for pkt in v_stream.encode(vf):
                out_c.mux(pkt)
            if fi % 200 == 0 or fi == total_frames - 1:
                print(f"  Frame {fi}/{total_frames} ({t:.1f}s)", flush=True)

        browser.close()

    for pkt in v_stream.encode():
        out_c.mux(pkt)

    print("Muxing audio...", flush=True)
    in_a = av.open(AUDIO_PATH)
    rs = av.AudioResampler(format="fltp", layout="stereo", rate=44100)
    for fr in in_a.decode(audio=0):
        for rf in rs.resample(fr):
            for pkt in a_stream.encode(rf):
                out_c.mux(pkt)
    for rf in rs.resample(None):
        for pkt in a_stream.encode(rf):
            out_c.mux(pkt)
    for pkt in a_stream.encode():
        out_c.mux(pkt)
    in_a.close()
    out_c.close()

    tw, th = 270, 480
    grid = Image.new("RGB", (tw * 4, th * 3), (8, 10, 16))
    for idx, k in enumerate(sorted(captured.keys())[:12]):
        sid, ts = sheet_frames[k]
        tile = captured[k].resize((tw, th), Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(tile)
        d.rectangle([6, 6, 155, 30], fill=(0, 0, 0))
        d.text((12, 10), f"{sid} {ts:.1f}s", fill=(255, 218, 80))
        grid.paste(tile, ((idx % 4) * tw, (idx // 4) * th))
    grid.save(OUT_SHEET, quality=92)

    mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"DONE: {OUT_MP4} ({mb:.2f} MB) | sheet: {OUT_SHEET}", flush=True)


if __name__ == "__main__":
    main()
