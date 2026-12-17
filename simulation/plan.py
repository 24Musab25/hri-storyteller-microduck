"""Turn word timings + a gesture plan into timed gesture events on the VIDEO timeline.

The video is: LEAD_IN_S of silence, the narration, TAIL_S of silence. So a word
spoken at audio time t appears at video time t + LEAD_IN_S. All times written to
CSV/markdown are video times.
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
from dataclasses import dataclass

import gestures as G

HERE = os.path.dirname(os.path.abspath(__file__))
STORIES = os.path.join(HERE, "stories")
LEAD_IN_S = 1.0
TAIL_S = 1.0
WINDOW_BEFORE_S = 1.0     # attention "movement window" = [start - 1, start + 3]
WINDOW_AFTER_S = 3.0


def tr_lower(s: str) -> str:
    return s.replace("I", "ı").replace("İ", "i").lower()


def norm(word: str) -> str:
    """Comparable token: Turkish lowercase, no punctuation/quotes/apostrophes, NFC."""
    w = unicodedata.normalize("NFC", tr_lower(word))
    w = w.replace("â", "a").replace("î", "i").replace("û", "u")
    return re.sub(r"[^\wçğıöşü]", "", w)


def load_words(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    words = d["words"] if isinstance(d, dict) else d
    # A token may hold several words (e.g. Whisper "Pıtır'ın") or punctuation only.
    out = []
    for w in words:
        n = norm(w["word"])
        if n:
            out.append({"word": w["word"], "n": n, "start": float(w["start"]), "end": float(w["end"])})
    return out


def find_phrase(words: list[dict], phrase: str, occurrence: int = 1) -> int:
    """Index of the first word of the occurrence-th match of phrase (token prefix match,
    so 'bakındı' also matches 'bakındı:' and Whisper's slightly different splits)."""
    toks = [norm(t) for t in phrase.split() if norm(t)]
    hits = []
    for i in range(len(words) - len(toks) + 1):
        if all(words[i + j]["n"] == toks[j] or words[i + j]["n"].startswith(toks[j])
               for j in range(len(toks))):
            hits.append(i)
    if len(hits) < occurrence:
        raise ValueError(f"ifade bulunamadi: '{phrase}' (occurrence={occurrence}, bulunan={len(hits)})")
    return hits[occurrence - 1]


@dataclass
class Planned:
    gesture: str
    start: float           # video time
    end: float
    trigger: str
    trigger_time: float    # video time of the trigger's first word

    @property
    def window(self):
        return (self.start - WINDOW_BEFORE_S, self.start + WINDOW_AFTER_S)


def plan_story(story: str, words_path: str | None = None, plan_path: str | None = None,
               strict: bool = False, log=print) -> tuple[list[Planned], list[dict]]:
    words_path = words_path or os.path.join(STORIES, f"story_{story}_words.json")
    plan_path = plan_path or os.path.join(STORIES, f"story_{story}_gestures.json")
    words = load_words(words_path)
    with open(plan_path, encoding="utf-8") as f:
        plan = json.load(f)
    lead, gap = float(plan.get("lead_s", 0.3)), float(plan.get("min_gap_s", 6.0))
    events: list[Planned] = []
    for item in plan["gestures"]:
        g = G.get(item["gesture"])
        i = find_phrase(words, item["trigger"], int(item.get("occurrence", 1)))
        t_trig = words[i]["start"] + LEAD_IN_S
        start = max(0.0, t_trig - lead)
        ev = Planned(g.name, round(start, 3), round(start + g.duration, 3), item["trigger"], round(t_trig, 3))
        if events and ev.start - events[-1].end < gap:
            msg = (f"KURAL IHLALI: '{ev.gesture}' ({ev.start:.1f} s) onceki jestin bitisinden "
                   f"({events[-1].gesture}, {events[-1].end:.1f} s) sadece {ev.start - events[-1].end:.1f} s sonra")
            if strict:
                raise ValueError(msg)
            log(msg + " -> bu jest ATLANDI")
            continue
        events.append(ev)
    return events, words


def video_duration(audio_seconds: float) -> float:
    return LEAD_IN_S + audio_seconds + TAIL_S
