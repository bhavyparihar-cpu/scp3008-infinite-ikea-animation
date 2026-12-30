import asyncio
import json
import os
import edge_tts

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
TARGET_WPM = 152.0  # Crisp, suspenseful SCP Shorts storytelling pace

SCENES = [
    {
        "id": "s1_entrance",
        "text": "One rainy evening, a man walked into a giant blue-and-yellow furniture store just to buy a lamp.",
    },
    {
        "id": "s2_vanish",
        "text": "The moment he lost sight of the sliding doors, they disappeared. Replaced by endless steel shelves.",
    },
    {
        "id": "s3_aisle",
        "text": "This is SCP-3008. An infinite pocket dimension where aisles stretch forever, and the food court magically refills itself.",
    },
    {
        "id": "s4_staff",
        "text": "By day, towering faceless employees in yellow shirts wander quietly past the sofas. No eyes. No mouth. Just waiting.",
    },
    {
        "id": "s5_fort",
        "text": "Hundreds of trapped shoppers survive by building wooden pallet forts between the beds. Watching the clock tick toward ten.",
    },
    {
        "id": "s6_lights_out",
        "text": "Because the instant the lights snap off, every single employee changes.",
    },
    {
        "id": "s7_chase",
        "text": "They unfold, sprint through the dark at terrifying speed, and hunt anything still inside. Politely repeating the same sentence without a mouth.",
    },
    {
        "id": "s8_dawn",
        "text": "At dawn, the lights flip back on and they instantly forget you exist. Climbing the highest rack only reveals the truth. There is no wall.",
    },
    {
        "id": "s9_escape",
        "text": "Even if you find the rare green exit and run into the rain, don't stop moving. Because according to Foundation logs, ten seconds later, one can step out behind you.",
    },
]

VOICE = "en-US-ChristopherNeural"
PITCH = "-2Hz"


async def synth(full_text: str, rate_pct: int):
    rate_str = f"{rate_pct:+d}%"
    comm = edge_tts.Communicate(
        full_text, VOICE, rate=rate_str, pitch=PITCH, boundary="WordBoundary"
    )
    path = os.path.join(OUT_DIR, "narration.mp3")
    words = []
    with open(path, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                s = chunk["offset"] / 10_000_000.0
                d = chunk["duration"] / 10_000_000.0
                words.append({"word": chunk["text"], "start": round(s, 4), "end": round(s + d, 4)})
    dur = words[-1]["end"] if words else 1.0
    return rate_str, words, dur, len(words) / (dur / 60.0)


async def synth_pa():
    # Eerie polite intercom voice for "The store is now closed. Please exit the building."
    comm = edge_tts.Communicate(
        "Excuse me. The store is now closed. Please exit the building.",
        "en-US-EricNeural",
        rate="-12%",
        pitch="-10Hz",
    )
    pa_path = os.path.join(OUT_DIR, "pa_closed.mp3")
    with open(pa_path, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
    print(f"Saved PA voice: {pa_path}")


async def main():
    full_text = " ".join(s["text"] for s in SCENES)
    rate_pct = 24
    best = None
    for attempt in range(4):
        rate_str, words, dur, wpm = await synth(full_text, rate_pct)
        print(f"Attempt {attempt + 1}: rate={rate_str} -> {len(words)} words, {dur:.2f}s, {wpm:.2f} WPM")
        err = abs(wpm - TARGET_WPM)
        if best is None or err < best[0]:
            best = (err, rate_str, words, dur, wpm)
        if err <= 2.5:
            break
        delta = round((TARGET_WPM - wpm) * 0.95)
        rate_pct = max(-10, min(55, rate_pct + (delta or (1 if TARGET_WPM > wpm else -1))))

    _, rate_str, words, dur, wpm = best
    if rate_str != f"{rate_pct:+d}%":
        rate_str, words, dur, wpm = await synth(full_text, int(rate_str.strip("%")))

    await synth_pa()

    def norm(tok):
        return "".join(ch.lower() for ch in tok if ch.isalnum())

    wi = 0
    scene_timings = []
    for s in SCENES:
        toks = [t for t in s["text"].replace("-", " ").split() if norm(t)]
        si = wi
        matched = 0
        while wi < len(words) and matched < len(tokens_or(toks)):
            wn = norm(words[wi]["word"])
            tn = norm(toks[matched])
            if not wn:
                wi += 1
                continue
            if wn == tn or tn.startswith(wn) or wn.startswith(tn):
                wi += 1
                matched += 1
            elif wi + 1 < len(words) and norm(words[wi + 1]["word"]) == tn:
                wi += 1
            else:
                matched += 1
        ei = max(si + 1, wi)
        st = words[si]["start"] if si < len(words) else 0.0
        en = words[min(ei - 1, len(words) - 1)]["end"] if words else st + 4.0
        scene_timings.append({**s, "start": round(st, 3), "end": round(en, 3)})

    scene_timings[0]["start"] = 0.0
    for i in range(len(scene_timings) - 1):
        mid = round((scene_timings[i]["end"] + scene_timings[i + 1]["start"]) / 2.0, 3)
        scene_timings[i]["end"] = mid
        scene_timings[i + 1]["start"] = mid

    # Add a subtle 2.0s breathing tail after narration so the PA whisper & rain ending hit hard
    meta = {
        "voice": VOICE,
        "rate": rate_str,
        "pitch": PITCH,
        "target_wpm": TARGET_WPM,
        "measured_wpm": round(wpm, 2),
        "total_words": len(words),
        "speech_duration_s": round(dur, 3),
        "video_duration_s": round(dur + 2.6, 3),
        "scenes": scene_timings,
        "words": words,
    }
    with open(os.path.join(OUT_DIR, "timing.json"), "w") as f:
        json.dump(meta, f, indent=2)

    print(f"FINAL: rate={rate_str} | {len(words)} words | {dur:.2f}s | {wpm:.2f} WPM")
    for sc in scene_timings:
        print(f"  {sc['id']:14s} {sc['start']:6.2f}s -> {sc['end']:6.2f}s | {sc['text']}")


def tokens_or(x):
    return x


if __name__ == "__main__":
    asyncio.run(main())
