"""Participant screen for the study: serves the page and the videos, saves answers.

    python -m screen.server            # then open http://127.0.0.1:8780 in Chrome

The page itself reports playback/calibration events to perception.logger
(http://127.0.0.1:8765), so start the logger first with the same participant code.
Answers go to data/responses/<code>_<time>.json and .csv (data/ is not in git).
"""
import argparse
import csv
import json
import re
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
STATIC = HERE / "static"
CONTENT = HERE / "content.json"
MEDIA = ROOT / "simulation" / "out"
STORIES = ROOT / "simulation" / "stories"
RESPONSES = ROOT / "data" / "responses"
VIDEOS = ["calibration.mp4", "A_moving.mp4", "A_static.mp4", "B_moving.mp4", "B_static.mp4"]

FILE_ID = re.compile(r"[A-Za-z0-9_-]+")
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".mp4": "video/mp4",
}
CSV_COLUMNS = ["participant", "group", "experimenter", "session", "story", "condition",
               "block", "item", "text", "response", "response_index", "correct",
               "category", "order", "rt_ms", "time"]


def inside(base, relative):
    """The file `relative` inside `base`, or None (blocks ../ tricks)."""
    path = (base / unquote(relative)).resolve()
    return path if path.is_relative_to(base.resolve()) and path.is_file() else None


def save(file_id, state, rows):
    RESPONSES.mkdir(parents=True, exist_ok=True)
    target = RESPONSES / f"{file_id}.json"
    tmp = target.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(target)
    # utf-8-sig so that Excel shows Turkish letters correctly.
    with (RESPONSES / f"{file_id}.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return target


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        path = url.path
        if path == "/":
            return self.send_file(STATIC / "index.html")
        if path == "/content.json":
            return self.send_file(CONTENT)
        if path.startswith("/static/"):
            return self.send_file(inside(STATIC, path[len("/static/"):]))
        if path.startswith("/media/"):
            return self.send_file(inside(MEDIA, path[len("/media/"):]))
        match = re.fullmatch(r"/api/questions/([AB])", path)
        if match:
            return self.send_file(STORIES / f"story_{match.group(1)}_questions.json")
        if path == "/api/exists":
            code = parse_qs(url.query).get("participant", [""])[0]
            files = (sorted(p.name for p in RESPONSES.glob(f"{code}_*.json"))
                     if FILE_ID.fullmatch(code) and RESPONSES.exists() else [])
            return self.send_json(200, {"files": files})
        self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/api/save":
            return self.send_json(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length))
            file_id, state, rows = body["file_id"], body["state"], body["rows"]
            if not FILE_ID.fullmatch(file_id):
                raise ValueError("file_id")
        except (ValueError, KeyError, TypeError) as error:
            return self.send_json(400, {"error": f"gecersiz kayit: {error}"})
        target = save(file_id, state, rows)
        print(f"kaydedildi ({state.get('last_stage')}): {target.relative_to(ROOT)}")
        self.send_json(200, {"ok": True})

    def send_json(self, code, body):
        payload = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def send_file(self, path):
        """Static file with HTTP Range support (browsers need it for video)."""
        if path is None or not path.is_file():
            return self.send_json(404, {"error": "dosya yok"})
        size = path.stat().st_size
        start, end, status = 0, size - 1, 200
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "").strip())
        if match and (match.group(1) or match.group(2)):
            if match.group(1):
                start = int(match.group(1))
                end = min(int(match.group(2)) if match.group(2) else size - 1, size - 1)
            else:
                start = max(0, size - int(match.group(2)))
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            status = 206
        self.send_response(status)
        self.send_header("Content-Type", TYPES.get(path.suffix.lower(), "application/octet-stream"))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "no-store")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with path.open("rb") as file:
                file.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = file.read(min(1 << 16, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # the browser stopped reading (normal for video)

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8780)
    parser.add_argument("--open", action="store_true", help="sayfayi tarayicida ac")
    args = parser.parse_args()

    missing = [name for name in VIDEOS if not (MEDIA / name).is_file()]
    if missing:
        print(f"UYARI: video eksik ({MEDIA}): {', '.join(missing)}")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}"
    print(f"Katilimci ekrani: {url}\nCevaplar: {RESPONSES}\nKapatmak icin Ctrl+C")
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
