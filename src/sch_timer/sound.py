"""Short WAV alerts using native OS playback, without Qt Multimedia."""
from importlib import import_module
from pathlib import Path
import shutil
import subprocess
import sys


class SoundPlayer:
    """Non-blocking alert playback; the caller provides the fallback beep."""

    def __init__(self, path: Path):
        self.path = path
        self._process = None

    def play(self) -> bool:
        if sys.platform == "win32":
            try:
                winsound = import_module("winsound")
                winsound.PlaySound(str(self.path), winsound.SND_FILENAME
                                   | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
                return True
            except (ImportError, OSError, RuntimeError):
                return False
        if sys.platform.startswith("linux"):
            if self._process is not None and self._process.poll() is None:
                # A previous short alert is still audible; don't stack sounds.
                return True
            self._process = None
            for name in ("paplay", "pw-play", "aplay"):
                executable = shutil.which(name)
                if executable is None:
                    continue
                try:
                    self._process = subprocess.Popen(
                        [executable, str(self.path)],
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    return True
                except OSError:
                    continue
        return False

    def poll_failed(self) -> bool:
        """Reap the Linux child and report a failed playback once."""
        if self._process is None:
            return False
        status = self._process.poll()
        if status is None:
            return False
        self._process = None
        return status != 0

    def close(self):
        if self._process is not None:
            process, self._process = self._process, None
            try:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=0.25)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=0.25)
            except (OSError, subprocess.TimeoutExpired):
                pass
