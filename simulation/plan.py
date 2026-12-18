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
    robot: str = "pitir"

    @property
    def window(self):
        return (self.start - WINDOW_BEFORE_S, self.start + WINDOW_AFTER_S)


@dataclass
class PlannedWorld:
    kind: str              # "cut" | "obj"
    arg: str               # set name | object state
    start: float
    end: float
    trigger: str
    entrance: bool = False


def _when(item, words, lead_default):
    """(video start, trigger text, trigger video time) of a plan item: either an
    absolute "at" (video seconds) or a "trigger" phrase (+ "offset", default -lead)."""
    if "at" in item:
        t = float(item["at"])
        return t, item.get("trigger", f"@{t:g}s"), t
    i = find_phrase(words, item["trigger"], int(item.get("occurrence", 1)))
    t_trig = words[i]["start"] + LEAD_IN_S
    return max(0.0, t_trig + float(item.get("offset", -lead_default))), item["trigger"], t_trig


def load_plan(story: str, plan_path: str | None = None) -> dict:
    plan_path = plan_path or os.path.join(STORIES, f"story_{story}_plan.json")
    with open(plan_path, encoding="utf-8") as f:
        return json.load(f)


def plan_story(story: str, words_path: str | None = None, plan_path: str | None = None,
               strict: bool = False, log=print):
    """-> (robot events, world events, plan dict, words). Rules:
    * Pıtır gestures: >= min_gap_s between the end of one and the start of the next
      (violations are skipped, or an error with strict).
    * friend gestures are reactions placed inside Pıtır's scenes; exempt from the gap
      rule (they play in BOTH conditions).
    * no gesture may span a scene cut (error)."""
    from engine_world import CUT_LEN   # local import: keeps plan.py light for v1 tools
    words_path = words_path or os.path.join(STORIES, f"story_{story}_words.json")
    words = load_words(words_path)
    plan = load_plan(story, plan_path)
    lead, gap = float(plan.get("lead_s", 0.3)), float(plan.get("min_gap_s", 6.0))

    world: list[PlannedWorld] = []
    for item in plan.get("world", []):
        st, trig, _ = _when(item, words, 0.0)
        if item["kind"] == "cut":
            world.append(PlannedWorld("cut", item["set"], round(st, 3), round(st + CUT_LEN, 3), trig,
                                      bool(item.get("entrance", False))))
        else:
            world.append(PlannedWorld("obj", item["state"], round(st, 3), round(st, 3), trig))
    world.sort(key=lambda w: w.start)

    events: list[Planned] = []
    for item in plan["gestures"]:
        g = G.get(item["gesture"])
        robot = item.get("robot", "pitir")
        st, trig, t_trig = _when(item, words, lead)
        ev = Planned(g.name, round(st, 3), round(st + g.duration, 3), trig, round(t_trig, 3), robot)
        for w in world:
            if w.kind == "cut" and ev.start < w.end and ev.end > w.start:
                raise ValueError(f"'{ev.gesture}' ({robot}, {ev.start:.1f}-{ev.end:.1f} s) sahne gecisini "
                                 f"({w.arg}, {w.start:.1f}-{w.end:.1f} s) kesiyor: tetikleyiciyi/ofseti degistir")
        prev = [e for e in events if e.robot == "pitir"]
        if robot == "pitir" and prev and ev.start - prev[-1].end < gap:
            msg = (f"KURAL IHLALI: '{ev.gesture}' ({ev.start:.1f} s) onceki jestin bitisinden "
                   f"({prev[-1].gesture}, {prev[-1].end:.1f} s) sadece {ev.start - prev[-1].end:.1f} s sonra")
            if strict:
                raise ValueError(msg)
            log(msg + " -> bu jest ATLANDI")
            continue
        events.append(ev)
    events.sort(key=lambda e: e.start)
    return events, world, plan, words


def set_at(plan: dict, world: list[PlannedWorld], t: float) -> str:
    """Set shown at video time t (switch happens at the middle of the black)."""
    from engine_world import FADE_OUT
    s = plan.get("first_set", "S1")
    for w in world:
        if w.kind == "cut" and t >= w.start + FADE_OUT:
            s = w.arg
    return s


def video_duration(audio_seconds: float) -> float:
    return LEAD_IN_S + audio_seconds + TAIL_S
