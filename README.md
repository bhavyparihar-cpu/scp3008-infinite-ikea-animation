# SCP-3008: The Store Is Now Closed (2D Animated Short)

A **100% genuine, frame-by-frame 2D/3D-projected vector animated Short** (`~72.5s`, `720×1280` 9:16, `30 fps`, H.264 `CRF 18` / AAC) based on **SCP-3008** (*"A Perfectly Normal, Regular Old IKEA"*, CC BY-SA 3.0) — built completely from code (HTML5 Canvas 2D + headless Chromium + PyAV), with **zero still photos**.

- **Video file:** [`scp3008_the_store_is_now_closed.mp4`](./scp3008_the_store_is_now_closed.mp4) — [direct download on GitHub](https://github.com/bhavyparihar-cpu/scp3008-infinite-ikea-animation/raw/main/scp3008_the_store_is_now_closed.mp4).

![Preview frames across 12 animation beats](./preview_frames.jpg)

## Animation Highlights
- **True 3D one-point perspective warehouse corridor:** receding steel orange-beam racks, cardboard flat-pack tiers, swinging yellow directional arrows, overhead fluorescent strip grid, and distant `FOOD COURT ▲` sign.
- **Domino blackout wave + echoing PA intercom:** fluorescent lights snap off sequentially from the horizon toward the camera while a red PA speaker grille radiates soundwaves over a bandpass-filtered, multi-tap echoing voice line: *"Excuse me. The store is now closed. Please exit the building."*
- **Articulated 2-bone human hero:** smooth walk cycle into the rainy automatic doors, bewildered head-turn as the exit vanishes, huddled breathing in the wooden pallet fort under fairy lights & flickering lantern, **full side-scrolling sprint cycle with red scarf physics & volumetric sweeping flashlight cone**, and exhausted collapse in pouring rain.
- **Uncanny faceless `SCP-3008-2` Staff:** both tall-spindly and squat-broad yellow-and-blue striped variants with smooth blank oval heads, passive jerky walk cycle + eerie 40° head tilt by day, and red-motion-smear lunging sprint chase by night.
- **Rainy bookend & `Incident 3008-1` twist:** opens and closes in pouring rain with animated puddle ripples on the exact same `FURNITURE` storefront facade—ending on `ELAPSED: 00:10` as the doors slide open behind him.
- **Infinite fractal zoom-out:** dawn snaps the lights back on, followed by an endless mathematically receding fluorescent grid with a spinning compass arrow.
- **Layered audio score:** stereo rain, friendly retail door chime, 60 Hz fluorescent hum, ticking watch toward 10:00 PM, stereo breaker-switch domino clunks, echoed intercom PA voice, sprinting footsteps, wet splashing footsteps, and final dread sub-drop.

## Credits & License
Based on **"SCP-3008"** (*A Perfectly Normal, Regular Old IKEA*) from the [SCP Foundation Wiki](https://scp-wiki.wikidot.com/scp-3008), released under **Creative Commons Attribution-ShareAlike 3.0 (CC BY-SA 3.0)**.

## Reproduce
```bash
pip install numpy pillow av edge-tts playwright
python3 generate_audio.py   # Synthesizes narrator (~153.6 WPM) + PA intercom clip
python3 build_sfx.py        # Synthesizes layered SFX + echoed PA mix -> final_mix.wav
python3 render_anim.py      # Encodes scp3008_the_store_is_now_closed.mp4 (CRF 18)
```
