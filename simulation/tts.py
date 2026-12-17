"""Temporary narration with edge-tts (Microsoft neural TTS), plus word timings.

    uv run --with edge-tts python story/tts.py --story A
    uv run --with edge-tts python story/tts.py --story B --voice tr-TR-AhmetNeural

Writes story/stories/story_<X>.mp3 and story_<X>_words.json
([{"word", "start", "end"}], seconds from the start of the audio). Use the SAME
voice and rate for both stories. Needs internet (edge-tts is an online service).
For the real recording use story/align_whisper.py instead (same JSON format).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os

import edge_tts

HERE = os.path.dirname(os.path.abspath(__file__))
STORIES = os.path.join(HERE, "stories")
DEFAULT_VOICE = "tr-TR-EmelNeural"
DEFAULT_RATE = "-10%"


async def synth(text: str, voice: str, rate: str, mp3: str) -> list[dict]:
    try:
        com = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    except TypeError:  # edge-tts < 7 always emits WordBoundary and has no `boundary` arg
        com = edge_tts.Communicate(text, voice, rate=rate)
    words = []
    with open(mp3, "wb") as f:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7           # 100 ns ticks -> s
                words.append({"word": chunk["text"], "start": round(start, 3),
                              "end": round(start + chunk["duration"] / 1e7, 3)})
    return words


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--story", default=None, help="A or B")
    ap.add_argument("--text", default=None, help="synthesize this text instead of a story")
    ap.add_argument("--out", default=None, help="mp3 path for --text (words JSON next to it)")
    ap.add_argument("--voice", default=DEFAULT_VOICE)
    ap.add_argument("--rate", default=DEFAULT_RATE)
    a = ap.parse_args()
    if a.text:
        text, mp3 = a.text, a.out or os.path.join(STORIES, "tts_text.mp3")
        out = os.path.splitext(mp3)[0] + "_words.json"
    else:
        if not a.story:
            ap.error("--story or --text is required")
        with open(os.path.join(STORIES, f"story_{a.story}.txt"), encoding="utf-8") as f:
            text = f.read().strip()
        mp3 = os.path.join(STORIES, f"story_{a.story}.mp3")
        out = os.path.join(STORIES, f"story_{a.story}_words.json")
    words = asyncio.run(synth(text, a.voice, a.rate, mp3))
    if not words:
        raise SystemExit("edge-tts returned no word timings")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"source": f"edge-tts {a.voice} rate={a.rate}", "words": words}, f,
                  ensure_ascii=False, indent=1)
    print(f"{mp3}\n{out}: {len(words)} words, last word ends at {words[-1]['end']:.1f} s")


if __name__ == "__main__":
    main()
