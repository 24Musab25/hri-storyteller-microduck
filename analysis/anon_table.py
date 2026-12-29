"""Builds the anonymised per-participant score table shared in the repo.

    python -m analysis.anon_table --data data --timelines stimuli --out results/anon_scores.csv

One row per participant and story. Only codes (P01-P24), the counterbalancing group and
scores are written: no demographics, timestamps, free-text answers or camera frames.
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from analysis.attention import CONFIG, measure, sessions_of

CODE = re.compile(r"^P\d\d_")


def load_onsets(timeline_dir):
    """Pıtır gesture onsets per story, as in analysis.attention.load."""
    return {p.stem.split("_")[1]: [e["timestamp_sec"] for e in json.loads(p.read_text(encoding="utf-8"))
                                   if e.get("duck_action")]
            for p in sorted(Path(timeline_dir).glob("timeline_*.json"))}


def recall_scores(path):
    x = pd.read_csv(path, encoding="utf-8-sig")
    rows = []
    for session, s in x[x.session.notna()].groupby("session"):
        q = s[s.block == "quiz"]
        correct = q.correct.astype(float)
        cat = q.category
        g = s[s.block == "godspeed"]
        value = lambda block, item: pd.to_numeric(
            s.loc[(s.block == block) & (s["item"] == item), "response"]).mean()
        rows.append({
            "participant": s.participant.iloc[0],
            "group": s.group.iloc[0],
            "order": int(session),
            "story": s.story.iloc[0],
            "condition": "gesture" if s.condition.iloc[0] == "gesture" else "static",
            "recall_total_0_12": int(correct[cat != "anafikir"].sum()),
            "recall_gesture_0_5": int(correct[cat.isin(["hareket", "neden"])].sum()),
            "recall_nongesture_0_5": int(correct[cat == "hareketsiz"].sum()),
            "recall_sequence_0_2": int(correct[cat == "sira"].sum()),
            "main_idea_0_1": int(correct[cat == "anafikir"].sum()),
            "animacy_1_5": round(pd.to_numeric(
                g.loc[g["item"].str.startswith("animacy"), "response"]).mean(), 3),
            "likeability_1_5": round(pd.to_numeric(
                g.loc[g["item"].str.startswith("likeability"), "response"]).mean(), 3),
            "effort_1_9": value("effort", "effort"),
            "interest_1_7": value("effort", "interest"),
            "movement_check_1_5": value("control", "movement"),
            "gesture_fit_1_5": value("control", "fit"),
        })
    return rows


def attention_scores(path, onsets):
    rows = []
    for meta, frames in sessions_of(path):
        if frames.empty:
            continue
        m = measure(frames, onsets[meta["story"]])
        usable = m["face_share"] >= CONFIG["min_face_share"]
        rows.append({
            "story": meta["story"],
            "face_share": round(m["face_share"], 3),
            "screen_facing_pct": round(100 * m["screen_ratio"], 1),
            "screen_facing_gesture_windows_pct": round(100 * m["window_ratio"], 1),
            "lookaways": m["lookaways"],
            "attention_usable": usable,
        })
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="data")
    parser.add_argument("--timelines", default="stimuli")
    parser.add_argument("--out", default="results/anon_scores.csv")
    args = parser.parse_args()

    data = Path(args.data)
    onsets = load_onsets(args.timelines)
    recall = pd.DataFrame([r for p in sorted((data / "responses").glob("*.csv"))
                           if CODE.match(p.name) for r in recall_scores(p)])
    attention = []
    for p in sorted(data.glob("*.csv")):
        if CODE.match(p.name):
            attention += [{"participant": p.name[:3], **r} for r in attention_scores(p, onsets)]
    table = recall.merge(pd.DataFrame(attention), on=["participant", "story"], how="left")
    # A participant below the face criterion in either story is excluded from all attention
    # measures (pre-registered rule; P03).
    bad = table.groupby("participant").attention_usable.transform("all") == False  # noqa: E712
    cols = ["screen_facing_pct", "screen_facing_gesture_windows_pct", "lookaways"]
    table.loc[bad, cols] = np.nan
    table["attention_usable"] = ~bad
    table = table.sort_values(["participant", "order"])
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False)
    print(f"{len(table)} satir, {table.participant.nunique()} katilimci -> {out}")
    print("Dikkat analizinden cikan:", sorted(table.loc[bad, "participant"].unique()) or "yok")


if __name__ == "__main__":
    main()
