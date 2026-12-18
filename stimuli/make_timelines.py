"""Ebrar's gesture tables -> the timelines Musab's analysis reads.

    python -m stimuli.make_timelines

Reads   simulation/out/<X>_gestures.csv        (gesture onsets, video time)
        simulation/stories/story_<X>_words.json (word times, audio time)
        simulation/stories/story_<X>_questions.json
Writes  stimuli/timeline_<X>.json:
        [{"timestamp_sec", "narration", "duck_action", "quiz_tag"}, ...]

- One row per Pitir gesture (duck_action = gesture name). Only Pitir: the friend
  robot and scene changes are the same in both conditions, so they are not
  gestures for the analysis (it treats every non-empty duck_action as an onset).
- One row per "hareketsiz" question (duck_action = ""), at the moment its answer
  is spoken. "hareket" questions are tagged on the gesture whose window holds them.
- quiz_tag uses the participant screen's ids (A_q1 ... A_q10).
Times are seconds from the start of the video, as playback_start marks it.
Run again whenever Ebrar re-renders the videos.
"""
import csv
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "simulation" / "out"
STORIES = ROOT / "simulation" / "stories"
HERE = Path(__file__).resolve().parent
PAD_S = 1.0  # Ebrar's videos: 1 s silence + narration + 1 s silence (checked below)


def norm(word):
    """Same token rule as simulation/plan.py."""
    w = unicodedata.normalize("NFC", word.replace("I", "ı").replace("İ", "i").lower())
    w = w.replace("â", "a").replace("î", "i").replace("û", "u")
    return re.sub(r"[^\wçğıöşü]", "", w)


def phrase_starts(words, phrase):
    """Audio start time of every occurrence of `phrase`."""
    tokens = [norm(t) for t in phrase.split() if norm(t)]
    seq = [w for w in words if norm(w["word"])]
    names = [norm(w["word"]) for w in seq]
    return [seq[i]["start"] for i in range(len(names) - len(tokens) + 1)
            if names[i:i + len(tokens)] == tokens]


def build(story):
    words = json.loads((STORIES / f"story_{story}_words.json").read_text(encoding="utf-8"))["words"]
    questions = json.loads((STORIES / f"story_{story}_questions.json").read_text(encoding="utf-8"))["questions"]
    with (OUT / f"{story}_gestures.csv").open(encoding="utf-8") as file:
        pitir = [r for r in csv.DictReader(file) if r["robot"] == "pitir"]

    # The 1 s offset must agree with Ebrar's own trigger times, or nothing lines up.
    for r in pitir:
        if r["tetikleyici_kelime"] == "(video basi)":
            continue
        starts = phrase_starts(words, r["tetikleyici_kelime"])
        trigger = float(r["tetikleyici_sn"])
        if not starts or min(abs(s + PAD_S - trigger) for s in starts) > 0.02:
            raise SystemExit(f"{story}: '{r['tetikleyici_kelime']}' zamani tutmuyor; "
                             "video ile kelime zamanlari farkli surumden olabilir.")

    rows, tagged = [], set()
    for r in pitir:
        lo, hi = float(r["pencere_basi"]), float(r["pencere_sonu"])
        tags = []
        for k, q in enumerate(questions, 1):
            starts = phrase_starts(words, q["anchor"])
            if q["tip"] == "hareket" and starts and lo <= starts[0] + PAD_S <= hi:
                tags.append(f"{story}_q{k}")
        tagged.update(tags)
        rows.append({"timestamp_sec": round(float(r["baslangic_sn"]), 3),
                     "narration": r["tetikleyici_kelime"], "duck_action": r["jest_adi"],
                     "quiz_tag": ",".join(tags)})

    for k, q in enumerate(questions, 1):
        qid = f"{story}_q{k}"
        starts = phrase_starts(words, q["anchor"])
        if not starts:
            raise SystemExit(f"{story}: soru {k} anchor metinde yok: {q['anchor']}")
        if q["tip"] == "hareketsiz":
            rows.append({"timestamp_sec": round(starts[0] + PAD_S, 3), "narration": q["anchor"],
                         "duck_action": "", "quiz_tag": qid})
        elif qid not in tagged:
            print(f"UYARI {story}: hareket sorusu {k} hicbir jest penceresine dusmuyor ({q['anchor']}).")
    return sorted(rows, key=lambda r: r["timestamp_sec"])


def main():
    for story in "AB":
        rows = build(story)
        path = HERE / f"timeline_{story}.json"
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        gestures = sum(1 for r in rows if r["duck_action"])
        print(f"{path.relative_to(ROOT)}: {gestures} jest, {len(rows) - gestures} hareketsiz soru ani")


if __name__ == "__main__":
    main()
