"""Word timings for a REAL narration recording (replaces the TTS timings).

    uv run --with faster-whisper python story/align_whisper.py --story A --audio kayit/A.wav

Runs faster-whisper (Turkish, CPU, int8, model 'small' by default) with word
timestamps, then ALIGNS the recognised words to the story text
(story/stories/story_<X>.txt) so the output lists the story's own words with
times. That way the gesture triggers and question anchors always match, even
where Whisper misspells a name ("Pıtır" -> "Pitir"). Unmatched words get times
interpolated from their neighbours; the match rate is printed (expect > 85 %).

Output: story/stories/story_<X>_words.json (same format as tts.py writes;
--out to write elsewhere). The first run downloads the model (~480 MB for small).
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from plan import STORIES, norm  # noqa: E402


def transcribe(audio: str, model_size: str, text_hint: str) -> list[dict]:
    from faster_whisper import WhisperModel
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, info = model.transcribe(audio, language="tr", word_timestamps=True,
                                      vad_filter=False, beam_size=5,
                                      initial_prompt=text_hint[:800])
    words = []
    for seg in segments:
        for w in seg.words or []:
            words.append({"word": w.word.strip(), "start": float(w.start), "end": float(w.end)})
    return words


def align(text_words: list[str], rec: list[dict]) -> tuple[list[dict], float]:
    a = [norm(w) for w in text_words]
    b = [norm(w["word"]) for w in rec]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    times: list[tuple[float, float] | None] = [None] * len(a)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            r = rec[blk.b + k]
            times[blk.a + k] = (r["start"], r["end"])
    # replaced spans of equal length: take Whisper's times one-to-one (names, typos)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "replace" and i2 - i1 == j2 - j1:
            for k in range(i2 - i1):
                times[i1 + k] = (rec[j1 + k]["start"], rec[j1 + k]["end"])
    matched = sum(t is not None for t in times) / max(1, len(a))
    # interpolate the rest between known neighbours
    known = [i for i, t in enumerate(times) if t is not None]
    if not known:
        raise SystemExit("hizalama basarisiz: hic eslesen kelime yok (yanlis hikaye/ses?)")
    out = []
    for i, w in enumerate(text_words):
        if times[i] is None:
            prev = max([k for k in known if k < i], default=None)
            nxt = min([k for k in known if k > i], default=None)
            if prev is None:
                s = e = times[nxt][0]
            elif nxt is None:
                s = e = times[prev][1]
            else:
                t0, t1 = times[prev][1], times[nxt][0]
                f0 = (i - prev) / (nxt - prev)
                f1 = (i - prev + 1) / (nxt - prev)
                s, e = t0 + (t1 - t0) * f0, t0 + (t1 - t0) * f1
            times[i] = (s, e)
        out.append({"word": w, "start": round(times[i][0], 3), "end": round(times[i][1], 3)})
    return out, matched


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--story", required=True)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--model", default="small", help="tiny / base / small / medium")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    with open(os.path.join(STORIES, f"story_{a.story}.txt"), encoding="utf-8") as f:
        text = f.read()
    text_words = [w for w in text.split() if norm(w)]
    rec = transcribe(a.audio, a.model, text)
    words, rate = align(text_words, rec)
    out = a.out or os.path.join(STORIES, f"story_{a.story}_words.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"source": f"faster-whisper {a.model} + text alignment ({rate:.0%} matched)",
                   "audio": os.path.abspath(a.audio), "words": words}, f, ensure_ascii=False, indent=1)
    print(f"{len(rec)} recognised words, {rate:.0%} of the story text matched -> {out}")
    if rate < 0.85:
        print("UYARI: eslesme orani dusuk; kaydin metne uydugunu ve dogru hikaye harfini kontrol edin.")


if __name__ == "__main__":
    main()
