"""Records one participant's attention features to CSV.

    python -m perception.logger --participant P01

The study web page reports playback/calibration events over HTTP, so that they
are stamped with the same monotonic clock as the camera frames:

    POST http://127.0.0.1:8765/event
    {"event": "playback_start", "session": 1, "story": "A", "condition": "gesture"}

    GET  http://127.0.0.1:8765/status
"""
import argparse
import csv
import json
import queue
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .core import (BASELINE, FEATURES, FaceTracker, baseline_from, is_head_facing,
                   is_screen_facing, load_config, open_camera)

EVENTS = {"calibration_start", "calibration_end", "playback_start", "playback_end"}
EVENT_FIELDS = ["session", "story", "condition"]
COLUMNS = ["timestamp", "event", *EVENT_FIELDS, *FEATURES]
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class Recorder:
    """Turns frames and events into CSV rows. Holds the calibration state."""

    def __init__(self, writer, config):
        self.writer = writer
        self.config = config
        self.baseline = (0.0,) * len(BASELINE)
        self.calibrated = False
        self._calibration = None

    def frame(self, t, features):
        row = {"timestamp": f"{t:.4f}", **features}
        if features["face_detected"]:
            if self._calibration is not None:
                self._calibration.append([features[k] for k in BASELINE])
            row["screen_facing"] = int(is_screen_facing(features, self.baseline, self.config))
            row["screen_facing_head"] = int(is_head_facing(features, self.baseline, self.config))
        else:
            row["screen_facing"] = row["screen_facing_head"] = 0
        self.writer.writerow(_rounded(row))

    def event(self, t, data):
        row = {"timestamp": f"{t:.4f}", "event": data["event"],
               **{k: data.get(k, "") for k in EVENT_FIELDS}}
        if data["event"] == "calibration_start":
            self._calibration = []
            self.calibrated = False
        elif data["event"] == "calibration_end":
            baseline = baseline_from(self._calibration or [])
            self._calibration = None
            if baseline:
                self.baseline, self.calibrated = baseline, True
                row.update(zip(BASELINE, baseline))
            else:
                print("UYARI: kalibrasyonda yuz gorulmedi, tekrarlayin.")
        self.writer.writerow(_rounded(row))
        print(f"olay: {data}")


def _rounded(row):
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in row.items()}


def make_handler(events, status):
    class Handler(BaseHTTPRequestHandler):
        def _reply(self, code, body):
            payload = json.dumps(body).encode()
            self.send_response(code)
            # The study page is served from another local port.
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_OPTIONS(self):
            self._reply(200, {})

        def do_GET(self):
            if self.path == "/status":
                self._reply(200, status)
            else:
                self._reply(404, {"error": "not found"})

        def do_POST(self):
            t = time.monotonic()  # stamp on arrival
            try:
                length = int(self.headers.get("Content-Length", 0))
                data = json.loads(self.rfile.read(length))
                if self.path != "/event" or data["event"] not in EVENTS:
                    raise ValueError
            except (ValueError, KeyError, TypeError):
                self._reply(400, {"error": f"event must be one of {sorted(EVENTS)}"})
                return
            events.put((t, data))
            self._reply(200, {"ok": True})

        def log_message(self, *args):
            pass

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--participant", required=True, help="kod, ornek P01")
    parser.add_argument("--camera", default="0")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--preview", action="store_true",
                        help="kurulum kontrolu icin goruntu goster (deneyde kullanmayin)")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.participant):
        parser.error("katilimci kodu yalnizca harf/rakam olmali (isim yazmayin)")

    import cv2

    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / f"{args.participant}_{time.strftime('%Y%m%d_%H%M%S')}.csv"
    camera = open_camera(args.camera)
    tracker = FaceTracker()
    events, status = queue.Queue(), {"face_detected": False, "calibrated": False}
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(events, status))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"Kayit: {path}\nOlaylar: http://127.0.0.1:{args.port}/event\nBitirmek icin Ctrl+C")

    with path.open("x", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        recorder = Recorder(writer, load_config())
        try:
            while True:
                ok, frame = camera.read()
                if not ok:
                    print("UYARI: kameradan goruntu alinamiyor, kayit durdu.")
                    break
                t = time.monotonic()
                features = tracker.measure(frame, t)
                while not events.empty():
                    recorder.event(*events.get())
                recorder.frame(t, features)
                file.flush()
                status.update(face_detected=bool(features["face_detected"]),
                              calibrated=recorder.calibrated)
                if args.preview:
                    text = (f"yaw {features['head_yaw']:.0f} pitch {features['head_pitch']:.0f}"
                            if features["face_detected"] else "yuz yok")
                    cv2.putText(frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    cv2.imshow("onizleme (q: cik)", frame)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break
        except KeyboardInterrupt:
            pass
        finally:
            server.shutdown()
            camera.release()
            tracker.close()
            cv2.destroyAllWindows()
    print(f"Kaydedildi: {path}")


if __name__ == "__main__":
    main()
