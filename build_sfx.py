"""
Cinema-grade procedural soundscape + eerie intercom PA reverb for SCP-3008.
Layers:
- Stereo pouring rain + muffled distant thunder (opening & ending bookend!)
- Subtle 60 Hz retail fluorescent hum inside the infinite warehouse
- Friendly retail sliding-door chime at entry
- Clock ticks building dread toward 10:00 PM
- Stereo domino breaker-switch CLUNK-CLUNK-CLUNK blackout rush
- Echoing bandpass-filtered PA intercom voice ("The store is now closed...")
- Pounding sprint footsteps + wood crate crash during night chase
- Bright warm fluorescent power-on surge at dawn
- Wet splashing footsteps + final deep dread sub-drop on the 10-second twist!
"""
import json
import os
import wave
import av
import numpy as np

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
SR = 44100
AUDIO_OFFSET = 0.22


def decode_audio(path: str) -> np.ndarray:
    c = av.open(path)
    rs = av.AudioResampler(format="fltp", layout="stereo", rate=SR)
    chunks = []
    for f in c.decode(audio=0):
        for rf in rs.resample(f):
            chunks.append(rf.to_ndarray().T)
    for rf in rs.resample(None):
        chunks.append(rf.to_ndarray().T)
    c.close()
    return np.vstack(chunks).astype(np.float32) if chunks else np.zeros((SR, 2), dtype=np.float32)


def add_mono(mix, sig, start_s, gain=1.0, pan=0.0):
    i0 = int(start_s * SR)
    if i0 >= len(mix) or len(sig) == 0:
        return
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    n = min(len(sig), len(mix) - i0)
    ang = (pan + 1.0) * (np.pi / 4.0)
    mix[i0:i0 + n, 0] += sig[:n] * float(np.cos(ang)) * gain
    mix[i0:i0 + n, 1] += sig[:n] * float(np.sin(ang)) * gain


def lp_fft(x, cutoff_hz):
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    H = 1.0 / np.sqrt(1.0 + (freqs / max(40.0, cutoff_hz)) ** 4)
    return np.fft.irfft(np.fft.rfft(x) * H, n=len(x)).astype(np.float32)


def bp_fft(x, f_lo, f_hi):
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    H = 1.0 / np.sqrt(1.0 + (f_lo / np.maximum(freqs, 1.0)) ** 4)
    H *= 1.0 / np.sqrt(1.0 + (freqs / f_hi) ** 4)
    return np.fft.irfft(np.fft.rfft(x) * H, n=len(x)).astype(np.float32)


def fade(n, a_s=0.01, r_s=0.1):
    e = np.ones(n, dtype=np.float32)
    na = min(n, max(1, int(a_s * SR)))
    nr = min(n, max(1, int(r_s * SR)))
    e[:na] = np.linspace(0, 1, na, dtype=np.float32)
    e[-nr:] *= np.linspace(1, 0, nr, dtype=np.float32)
    return e


def synth_rain(dur, seed=5):
    n = int(dur * SR)
    rng = np.random.default_rng(seed)
    w = rng.standard_normal(n).astype(np.float32)
    # Soft sizzling rain + low asphalt patter
    out = bp_fft(w, 650.0, 4200.0) * 0.55 + lp_fft(w, 420.0) * 0.28
    return out * fade(n, 0.25, 0.45)


def synth_boom(dur=1.6, f0=120.0, f1=30.0, seed=7):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
    freq = f1 + (f0 - f1) * np.exp(-t * 4.8)
    sub = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 2.4)
    noise = lp_fft(np.random.default_rng(seed).standard_normal(n).astype(np.float32), 240.0) * np.exp(-t * 7.0) * 0.6
    return (sub + noise).astype(np.float32) * fade(n, 0.005, 0.2)


def synth_door_chime():
    # Friendly two-tone retail store chime (E5 -> C5)
    def note(f, d):
        n = int(d * SR)
        t = np.linspace(0, d, n, endpoint=False, dtype=np.float32)
        return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 3.8) * fade(n, 0.008, 0.06)
    out = np.zeros(int(1.2 * SR), dtype=np.float32)
    n1, n2 = note(659.25, 0.55), note(523.25, 0.75)
    out[:len(n1)] += n1
    out[int(0.24 * SR):int(0.24 * SR) + len(n2)] += n2 * 0.85
    return out


def synth_breaker_clunk(seed=1):
    n = int(0.14 * SR)
    t = np.linspace(0, 0.14, n, endpoint=False, dtype=np.float32)
    noise = np.random.default_rng(seed).standard_normal(n).astype(np.float32)
    pop = bp_fft(noise, 400, 2600) * np.exp(-t * 45) * 0.9
    thud = np.sin(2 * np.pi * 115 * t) * np.exp(-t * 32) * 0.65
    return (pop + thud).astype(np.float32)


def synth_footstep(wet=False, seed=1):
    n = int(0.18 * SR)
    t = np.linspace(0, 0.18, n, endpoint=False, dtype=np.float32)
    noise = np.random.default_rng(seed).standard_normal(n).astype(np.float32)
    if wet:
        splash = bp_fft(noise, 900, 4800) * np.exp(-t * 22) * 0.7
        thud = lp_fft(noise, 240) * np.exp(-t * 26) * 0.8
        return (splash + thud).astype(np.float32)
    thud = np.sin(2 * np.pi * 88 * t) * np.exp(-t * 28) * 0.75 + lp_fft(noise, 320) * np.exp(-t * 30) * 0.5
    return thud.astype(np.float32)


def synth_tick():
    n = int(0.035 * SR)
    t = np.linspace(0, 0.035, n, endpoint=False, dtype=np.float32)
    return (np.sin(2 * np.pi * 1650 * t) * np.exp(-t * 150)).astype(np.float32)


def synth_fl_hum(dur):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
    sig = 0.5 * np.sin(2 * np.pi * 60 * t) + 0.35 * np.sin(2 * np.pi * 120 * t) + 0.18 * np.sin(2 * np.pi * 180 * t)
    return sig.astype(np.float32) * fade(n, 0.3, 0.15)


def synth_eerie_pad(dur, f_root=55.0):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
    sig = (
        0.5 * np.sin(2 * np.pi * f_root * t)
        + 0.35 * np.sin(2 * np.pi * (f_root * 1.007) * t)
        + 0.25 * np.sin(2 * np.pi * (f_root * 1.498) * t)
        + 0.14 * np.sin(2 * np.pi * (f_root * 2.119) * t)
    )
    sig *= 0.65 + 0.35 * np.sin(2 * np.pi * 0.17 * t)
    return lp_fft(sig.astype(np.float32), 380.0) * fade(n, 0.7, 0.8)


def intercom_reverb(mono: np.ndarray) -> np.ndarray:
    """Telephone/PA speaker bandpass + ghostly warehouse multi-tap echo."""
    x = bp_fft(mono, 420.0, 2700.0)
    out = np.zeros(len(x) + int(1.6 * SR), dtype=np.float32)
    out[:len(x)] += x
    for delay_s, decay in [(0.21, 0.38), (0.43, 0.22), (0.68, 0.12), (0.98, 0.06)]:
        d = int(delay_s * SR)
        out[d:d + len(x)] += x * decay
    return out


def build_mix():
    with open(os.path.join(OUT_DIR, "timing.json")) as f:
        meta = json.load(f)

    voice = decode_audio(os.path.join(OUT_DIR, "narration.mp3"))
    pa_raw = decode_audio(os.path.join(OUT_DIR, "pa_closed.mp3"))[:, 0]
    pa_echo = intercom_reverb(pa_raw)

    total_s = max(meta["video_duration_s"], len(voice) / SR + 2.6)
    ns = int(total_s * SR)

    v_track = np.zeros((ns, 2), dtype=np.float32)
    vo = int(AUDIO_OFFSET * SR)
    vn = min(len(voice), ns - vo)
    v_track[vo:vo + vn] = voice[:vn]
    vp = float(np.max(np.abs(v_track)) + 1e-6)
    v_track = (v_track / vp) * 0.88

    bed = np.zeros((ns, 2), dtype=np.float32)
    sc = {s["id"]: (s["start"] + AUDIO_OFFSET, s["end"] + AUDIO_OFFSET) for s in meta["scenes"]}

    # Global eerie liminal drone
    add_mono(bed, synth_eerie_pad(total_s, 46.25), 0.0, gain=0.13)

    # s1: Rainy evening + friendly retail chime when sliding doors open
    s1a, s1b = sc["s1_entrance"]
    add_mono(bed, synth_rain(s1b - s1a + 0.8, 11), 0.0, gain=0.18, pan=-0.15)
    add_mono(bed, synth_rain(s1b - s1a + 0.8, 19), 0.0, gain=0.16, pan=0.2)
    add_mono(bed, synth_door_chime(), s1a + 1.4, gain=0.14)

    # s2..s5: Faint eerie fluorescent warehouse hum
    s2a, s5b = sc["s2_vanish"][0], sc["s5_fort"][1]
    add_mono(bed, synth_fl_hum(s5b - s2a), s2a, gain=0.055)
    add_mono(bed, synth_boom(1.1, 100, 34, 2), sc["s2_vanish"][0] + 1.3, gain=0.18)

    # s5: Subtle ticking watch counting toward 10:00 PM
    s5a, s5b = sc["s5_fort"]
    tt = s5a + 1.2
    while tt < s5b - 0.15:
        add_mono(bed, synth_tick(), tt, gain=0.09, pan=0.2)
        tt += 0.55

    # s6: DOMINO BREAKER CLUNK WAVE sweeping L->R + echoing PA voice!
    s6a, s6b = sc["s6_lights_out"]
    for i in range(9):
        add_mono(bed, synth_breaker_clunk(100 + i), s6a + 0.25 + i * 0.13, gain=0.22 - i * 0.01, pan=-0.8 + i * 0.2)
    add_mono(bed, synth_boom(1.6, 130, 28, 9), s6a + 1.42, gain=0.34)
    # Mix ghostly PA intercom softly under end of s6 / start of s7!
    add_mono(bed, pa_echo, s6b - 1.35, gain=0.23, pan=0.0)

    # s7: Rapid sprinting footstep thuds during chase!
    s7a, s7b = sc["s7_chase"]
    ft = s7a + 0.2
    fi = 0
    while ft < s7b - 0.2:
        add_mono(bed, synth_footstep(wet=False, seed=200 + fi), ft, gain=0.16, pan=-0.25 if fi % 2 == 0 else 0.25)
        ft += 0.26
        fi += 1

    # s8: Bright dawn fluorescent snap back ON
    s8a, s8b = sc["s8_dawn"]
    add_mono(bed, synth_door_chime(), s8a + 0.15, gain=0.08)
    add_mono(bed, synth_fl_hum(s8b - s8a), s8a + 0.2, gain=0.05)

    # s9: Rainy parking lot bookend + wet splashing footsteps + final dread sub-drop!
    s9a, s9b = sc["s9_escape"]
    add_mono(bed, synth_rain(total_s - s9a, 31), s9a + 0.6, gain=0.19, pan=-0.2)
    add_mono(bed, synth_rain(total_s - s9a, 47), s9a + 0.6, gain=0.17, pan=0.25)
    # Eerie wet footsteps stepping out 10s later!
    for idx, off_s in enumerate([total_s - 2.6, total_s - 2.0, total_s - 1.45]):
        add_mono(bed, synth_footstep(wet=True, seed=300 + idx), off_s, gain=0.26, pan=0.0)
    add_mono(bed, synth_boom(2.3, 120, 24, 99), total_s - 1.85, gain=0.40)

    # Duck bed gently under main narrator voice (keeps PA/rain audible in pauses!)
    env = np.abs(v_track[:, 0]) + np.abs(v_track[:, 1])
    k = np.ones(int(0.08 * SR), dtype=np.float32) / int(0.08 * SR)
    smooth = np.convolve(env, k, mode="same")
    duck = 1.0 - 0.36 * np.clip(smooth / 0.16, 0.0, 1.0)
    bed *= duck[:, None]

    mix = v_track + bed
    pk = float(np.max(np.abs(mix)) + 1e-6)
    mix = (np.tanh(mix / pk * 1.15) * 0.92) if pk > 0.93 else (mix * 0.95)

    out_wav = os.path.join(OUT_DIR, "final_mix.wav")
    pcm = np.clip(mix * 32767, -32768, 32767).astype(np.int16)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"Saved {out_wav} | {total_s:.2f}s | peak={float(np.max(np.abs(mix))):.3f}")


if __name__ == "__main__":
    build_mix()
