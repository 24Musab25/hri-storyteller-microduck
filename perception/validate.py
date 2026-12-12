"""Scripted validation of the screen-facing detector (run by team members).

    python -m perception.validate --person ekip1

Follow the instruction shown in the window / terminal. Reports frame-level
agreement between the detector and the script.
"""
import argparse
import csv
import re
import time

from .core import (BASELINE, FaceTracker, baseline_from, is_head_facing, is_screen_facing,
                   load_config, open_camera, remove_blinks)
from .logger import DATA_DIR

# (label, instruction, expected screen_facing)
SCRIPT = [
    ("screen", "EKRANA BAK", 1),
    ("phone", "TELEFONA BAK", 0),
    ("screen", "EKRANA BAK", 1),
    ("left", "SOLA BAK", 0),
    ("screen", "EKRANA BAK", 1),
    ("right", "SAGA BAK", 0),
    ("screen", "EKRANA BAK", 1),
    ("eyes_closed", "GOZLERINI KAPAT", 0),
    ("screen", "EKRANA BAK", 1),
    ("eyes_left", "BAS SABIT, GOZLE SOLA", 0),
    ("screen", "EKRANA BAK", 1),
    ("eyes_right", "BAS SABIT, GOZLE SAGA", 0),
    ("screen", "EKRANA BAK", 1),
    ("eyes_down", "BAS SABIT, GOZLE ASAGI", 0),
]
CALIBRATION_S, SEGMENT_S = 5.0, 6.0
TRANSITION_S = 1.5  # reaction time, left out of the score


def summarise(rows):
    """rows: (label, expected, screen_facing)."""
    result = {"overall": sum(r[1] == r[2] for r in rows) / len(rows)}
    for label in dict.fromkeys(r[0] for r in rows):
        part = [r for r in rows if r[0] == label]
        result[label] = sum(r[1] == r[2] for r in part) / len(part)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--person", required=True, help="kod, ornek ekip1")
    parser.add_argument("--camera", default="0")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.person):
        parser.error("kod yalnizca harf/rakam olmali")

    import cv2
    import numpy as np

    config = load_config()
    camera, tracker = open_camera(args.camera), FaceTracker()

    def segment(text, seconds):
        print(f">>> {text}", flush=True)
        start = time.monotonic()
        while (elapsed := time.monotonic() - start) < seconds:
            ok, frame = camera.read()
            if not ok:
                raise SystemExit("Kameradan goruntu alinamiyor.")
            yield elapsed, tracker.measure(frame, time.monotonic())
            board = np.zeros((300, 800, 3), np.uint8)
            cv2.putText(board, text, (40, 170), cv2.FONT_HERSHEY_SIMPLEX, 1.8, (255, 255, 255), 3)
            cv2.imshow("dogrulama", board)
            cv2.waitKey(1)

    calibration = [[f[k] for k in BASELINE]
                   for _, f in segment("KALIBRASYON: EKRANA BAK", CALIBRATION_S)
                   if f["face_detected"]]
    baseline = baseline_from(calibration)
    if not baseline:
        raise SystemExit("Kalibrasyonda yuz gorulmedi.")

    rows, head_rows, raw = [], [], []
    for label, text, expected in SCRIPT:
        frames = list(segment(text, SEGMENT_S))
        t = [elapsed for elapsed, _ in frames]
        head = [int(f["face_detected"] and is_head_facing(f, baseline, config)) for _, f in frames]
        unfiltered = [int(f["face_detected"] and is_screen_facing(f, baseline, config))
                      for _, f in frames]
        facing = remove_blinks(t, unfiltered, head, config["blink_max_s"])
        for k, (elapsed, f) in enumerate(frames):
            if elapsed < TRANSITION_S:
                continue
            rows.append((label, expected, int(facing[k])))
            head_rows.append((label, expected, head[k]))
            raw.append([label, expected, int(facing[k]), head[k], f["face_detected"],
                        *(f.get(key, "") for key in BASELINE), f.get("eye_closure", ""), *baseline])

    camera.release()
    tracker.close()
    cv2.destroyAllWindows()

    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / f"validation_{args.person}_{time.strftime('%Y%m%d_%H%M%S')}.csv"
    with path.open("x", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["segment", "expected", "screen_facing", "screen_facing_head",
                         "face_detected", *BASELINE, "eye_closure",
                         *(f"baseline_{k}" for k in BASELINE)])
        writer.writerows(raw)

    print("\nKalibrasyon: " + ", ".join(f"{k}={v:.2f}" for k, v in zip(BASELINE, baseline)))
    head_only = summarise(head_rows)
    print(f"{'':15s} bas+goz  yalniz bas")
    for name, value in summarise(rows).items():
        print(f"{name:15s} {value:7.1%}  {head_only[name]:9.1%}")
    print(f"Ham veri: {path}")


if __name__ == "__main__":
    main()
