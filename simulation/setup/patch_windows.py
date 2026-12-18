"""infer_policy.py'yi Windows'ta calisacak hale getirir.

Kullanim (microduck_rl klasorunde):
    uv run python patch_windows.py

- termios/tty (sadece Linux/Mac) importlarini opsiyonel yapar
- Windows icin msvcrt tabanli bir klavye okuyucu ekler
- Orijinal dosyanin yedegini infer_policy.py.bak olarak saklar
"""
import shutil
from pathlib import Path

path = Path("scripts/infer_policy.py")
src = path.read_text(encoding="utf-8")

if "_WinTerminalInput" in src:
    print("Dosya zaten yamali, bir sey yapilmadi.")
    raise SystemExit(0)

shutil.copy(path, path.with_name("infer_policy.py.bak"))

old_imports = "import termios\nimport threading\nimport time\nimport tty\n"
new_imports = (
    "try:\n"
    "    import termios\n"
    "    import tty\n"
    "except ImportError:  # Windows\n"
    "    termios = tty = None\n"
    "import threading\nimport time\n"
)
assert old_imports in src, "Import blogu bulunamadi; dosya degismis olabilir."
src = src.replace(old_imports, new_imports, 1)

anchor = "\nclass PolicyInference:"
assert anchor in src, "PolicyInference sinifi bulunamadi; dosya degismis olabilir."
win_block = '''
if os.name == "nt":
    import msvcrt
    import _thread

    class _WinTerminalInput(TerminalInput):
        """Windows icin klavye okuyucu (msvcrt). Tuslar terminal penceresinden okunur."""

        _WIN_ARROWS = {"H": "up", "P": "down", "M": "right", "K": "left"}

        def __init__(self):
            self._queue = queue.Queue()
            self.enabled = True
            self._old_attrs = None
            self._stop = threading.Event()

        def __enter__(self):
            threading.Thread(target=self._reader, daemon=True).start()
            return self

        def __exit__(self, *exc):
            self._stop.set()

        def _reader(self):
            while not self._stop.is_set():
                if not msvcrt.kbhit():
                    time.sleep(0.01)
                    continue
                ch = msvcrt.getwch()
                if ch in ("\\x00", "\\xe0"):  # ok tuslari iki karakter gelir
                    name = self._WIN_ARROWS.get(msvcrt.getwch())
                    if name:
                        self._queue.put(name)
                    continue
                if ch == "\\x03":  # Ctrl+C
                    _thread.interrupt_main()
                    return
                self._queue.put(ch.lower() if ch.isalpha() else ch)

    TerminalInput = _WinTerminalInput

'''
src = src.replace(anchor, "\n" + win_block + anchor[1:], 1)

path.write_text(src, encoding="utf-8")
print("Yama uygulandi: scripts/infer_policy.py  (yedek: scripts/infer_policy.py.bak)")
