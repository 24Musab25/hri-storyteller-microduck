"""Screen-facing analysis (H2a, H2b) and figures.

    python -m analysis.attention --data data --timelines stimuli --out results
    python -m analysis.attention --data data/fake --timelines data/fake --out results/fake
"""
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from perception.core import load_config, remove_blinks

CONFIG = json.loads((Path(__file__).resolve().parent / "config.json").read_text())
CONDITIONS = ["static", "gesture"]
COLORS = {"static": "#eb6834", "gesture": "#2a78d6"}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e1e0d9"
MEASURES = {  # column: (axis title, scale)
    "screen_ratio": ("Screen-facing, whole story (%)", 100),
    "window_ratio": ("Screen-facing around gestures (%)", 100),
    "lookaways": ("Look-away episodes (count)", 1),
}


def sessions_of(path):
    """Yields (meta, frames) per story; frames have t relative to playback start."""
    log = pd.read_csv(path, dtype={"event": str, "story": str, "condition": str})
    calibrated = ((log.event == "calibration_end") & log.head_yaw.notna()).any()
    if not calibrated:
        print(f"UYARI {path.name}: basarili kalibrasyon yok.")
    found, start = {}, None
    for i, event in log.event.dropna().items():
        if event == "playback_start":
            start = i
        elif event == "playback_end" and start is not None:
            row = log.loc[start]
            frames = log.loc[start:i]
            frames = frames[frames.event.isna()].copy()
            frames["t"] = frames.timestamp - row.timestamp
            if "screen_facing_head" in frames and frames.screen_facing_head.notna().all():
                frames["screen_facing"] = remove_blinks(
                    frames.t.to_numpy(), frames.screen_facing, frames.screen_facing_head,
                    load_config()["blink_max_s"])
            meta = {"session": int(row.session), "story": row.story, "condition": row.condition}
            found[meta["session"]] = (meta, frames)  # a replay replaces the earlier one
            start = None
    yield from found.values()


def count_lookaways(t, facing, min_s):
    count, since = 0, None
    for now, looking in zip(t, facing):
        if not looking:
            since = now if since is None else since
        else:
            if since is not None and now - since >= min_s:
                count += 1
            since = None
    if since is not None and t[-1] - since >= min_s:
        count += 1
    return count


def measure(frames, onsets):
    t, facing = frames.t.to_numpy(), frames.screen_facing.to_numpy()
    window = np.zeros(len(t), bool)
    for onset in onsets:
        window |= (t >= onset - CONFIG["window_before_s"]) & (t <= onset + CONFIG["window_after_s"])
    return {
        "screen_ratio": facing.mean(),
        "screen_ratio_head": (frames.screen_facing_head.mean()
                              if "screen_facing_head" in frames else np.nan),
        "window_ratio": facing[window].mean() if window.any() else np.nan,
        "lookaways": count_lookaways(t, facing, CONFIG["lookaway_min_s"]),
        "face_share": frames.face_detected.mean(),
        "smile": frames.smile_score.mean(),
    }


def load(data_dir, timeline_dir):
    onsets = {}
    for path in sorted(Path(timeline_dir).glob("timeline_*.json")):
        onsets[path.stem.split("_")[1]] = [
            e["timestamp_sec"] for e in json.loads(path.read_text()) if e.get("duck_action")]
    summary, series, seen = [], [], set()
    for path in sorted(Path(data_dir).glob("P*.csv")):
        participant = path.name.split("_")[0]
        if participant in seen:
            raise SystemExit(f"{participant} icin birden fazla dosya var; gecersiz olani tasiyin.")
        seen.add(participant)
        for meta, frames in sessions_of(path):
            if frames.empty:
                continue
            if meta["story"] not in onsets:
                raise SystemExit(f"timeline_{meta['story']}.json bulunamadi: {timeline_dir}")
            key = {"participant": participant, **meta}
            summary.append({**key, **measure(frames, onsets[meta["story"]])})
            bins = (frames.t // CONFIG["bin_s"]) * CONFIG["bin_s"]
            for second, value in frames.groupby(bins).screen_facing.mean().items():
                series.append({**key, "second": second, "facing": value})
    if not summary:
        raise SystemExit(f"Oynatma kaydi bulunamadi: {data_dir}")
    return pd.DataFrame(summary), pd.DataFrame(series), onsets


def paired_table(summary):
    """One row per participant, only those usable in both conditions."""
    bad = summary.loc[summary.face_share < CONFIG["min_face_share"], "participant"]
    wide = summary[~summary.participant.isin(bad)].pivot(
        index="participant", columns="condition", values=[*MEASURES, "smile"])
    return wide.dropna(), sorted(set(bad))


def compare(gesture, static):
    diff = np.asarray(gesture, float) - np.asarray(static, float)
    n = len(diff)
    result = {"n": n, "static_mean": np.mean(static), "gesture_mean": np.mean(gesture),
              "mean_diff": diff.mean()}
    if n < 3 or np.ptp(diff) == 0:
        return {**result, "test": "not testable"}
    half = stats.t.ppf(0.975, n - 1) * stats.sem(diff)
    if stats.shapiro(diff).pvalue < 0.05:
        test, p = "wilcoxon", stats.wilcoxon(diff).pvalue
    else:
        test, p = "paired t", stats.ttest_1samp(diff, 0).pvalue
    return {**result, "ci_low": diff.mean() - half, "ci_high": diff.mean() + half,
            "dz": diff.mean() / diff.std(ddof=1), "test": test, "p": p}


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=MUTED, length=0, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def finish(fig, path, fake):
    if fake:
        fig.text(0.5, 0.5, "SIMULATED DATA", ha="center", va="center", fontsize=44,
                 color=INK, alpha=0.12, rotation=20)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_timeseries(series, onsets, excluded, path, fake):
    series = series[~series.participant.isin(excluded)]
    stories = sorted(series.story.unique())
    fig, axes = plt.subplots(len(stories), 1, figsize=(10, 3.2 * len(stories)),
                             sharey=True, squeeze=False, layout="constrained")
    for ax, story in zip(axes[:, 0], stories):
        for onset in onsets[story]:
            ax.axvline(onset, color=MUTED, linewidth=0.8, linestyle=":")
        for condition in CONDITIONS:
            part = series[(series.story == story) & (series.condition == condition)]
            table = part.pivot(index="second", columns="participant", values="facing") * 100
            # Only seconds that every participant reached.
            table = table.dropna().rolling(CONFIG["smooth_bins"], center=True, min_periods=1).mean()
            if table.empty:
                continue
            mean, n = table.mean(axis=1), table.shape[1]
            ax.plot(table.index, mean, color=COLORS[condition], linewidth=2,
                    label=f"{condition.title()} (n={n})")
            if n > 1:
                half = stats.t.ppf(0.975, n - 1) * table.std(axis=1) / np.sqrt(n)
                ax.fill_between(table.index, (mean - half).clip(0), (mean + half).clip(upper=100),
                                color=COLORS[condition], alpha=0.15, linewidth=0)
        style(ax)
        ax.set_title(f"Story {story}", loc="left", color=INK, fontsize=11)
        ax.set_ylabel("Screen-facing (%)", color=MUTED, fontsize=9)
        ax.legend(frameon=False, fontsize=9, loc="lower left")
    axes[0, 0].set_ylim(0, 103)
    axes[-1, 0].set_xlabel(f"Time in story (s)   ·   {CONFIG['smooth_bins'] * CONFIG['bin_s']:g} s moving average, "
                             "95% CI   ·   dotted lines: gesture onsets", color=MUTED, fontsize=9)
    finish(fig, path, fake)


def plot_conditions(wide, path, fake):
    """One line per participant, black dots for the mean."""
    fig, axes = plt.subplots(1, len(MEASURES), figsize=(10, 3.8), layout="constrained")
    for ax, (column, (title, scale)) in zip(axes, MEASURES.items()):
        values = wide[column][CONDITIONS] * scale
        for _, row in values.iterrows():
            ax.plot([0, 1], row, color=GRID, linewidth=1, zorder=1)
        for x, condition in enumerate(CONDITIONS):
            ax.scatter([x] * len(values), values[condition], s=36, color=COLORS[condition],
                       edgecolor="white", linewidth=1, zorder=2)
        ax.plot([0, 1], values.mean(), color=INK, linewidth=2, marker="D", markersize=7, zorder=3)
        style(ax)
        ax.set_xticks([0, 1], [c.title() for c in CONDITIONS])
        ax.set_xlim(-0.3, 1.3)
        ax.set_title(title, loc="left", color=INK, fontsize=10)
    fig.supxlabel(f"Lines: participants (n={len(wide)})   ·   diamonds: mean", color=MUTED, fontsize=9)
    finish(fig, path, fake)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="data")
    parser.add_argument("--timelines", default="stimuli")
    parser.add_argument("--out", default="results")
    args = parser.parse_args()

    summary, series, onsets = load(args.data, args.timelines)
    wide, excluded = paired_table(summary)
    fake = (Path(args.data) / "FAKE").exists()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    summary.round(4).to_csv(out / "sessions.csv", index=False)
    if wide.empty:
        raise SystemExit("Iki kosulu da tamamlayan kullanilabilir katilimci yok.")
    tests = pd.DataFrame([
        {"measure": m, **compare(wide[m]["gesture"], wide[m]["static"])}
        for m in [*MEASURES, "smile"]])
    tests.to_csv(out / "tests.csv", index=False)
    plot_timeseries(series, onsets, excluded, out / "timeseries.png", fake)
    plot_conditions(wide, out / "conditions.png", fake)

    if fake:
        print("*** SAHTE VERI: sonuclarin bir anlami yok ***")
    print(f"Katilimci: {summary.participant.nunique()}, analizde: {len(wide)}, "
          f"yuz orani dusuk oldugu icin cikarilan: {excluded or 'yok'}")
    print(tests.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    print("p degerleri duzeltilmemis (Holm-Bonferroni tum ikincil testlerle birlikte yapilir).")
    print(f"Ciktilar: {out}/")


if __name__ == "__main__":
    main()
