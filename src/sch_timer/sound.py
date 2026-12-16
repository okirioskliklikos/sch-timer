"""Non-blocking PCM WAV alerts using native audio playback."""
from array import array
from importlib import import_module
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import wave

from .settings import DEFAULT_VOLUME, parse_size


def scaled_wav(path: Path, volume: int) -> bytes:
    """Scale signed 16-bit PCM samples without changing duration or format."""
    volume = parse_size(volume, DEFAULT_VOLUME, 0, 100)
    with wave.open(str(path), "rb") as wav:
        if wav.getsampwidth() != 2 or wav.getcomptype() != "NONE":
            raise ValueError("Expected 16-bit PCM WAV")
        params = wav.getparams()
        samples = array("h")
        samples.frombytes(wav.readframes(wav.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()
    samples = array("h", (round(sample * volume / 100) for sample in samples))
    if sys.byteorder != "little":
        samples.byteswap()
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setparams(params)
        wav.writeframes(samples.tobytes())
    return buffer.getvalue()


class SoundPlayer:
    """Play via the default audio output; report failures for the GUI fallback."""

    def __init__(self, path: Path):
        self.path = path
        self._process = None
        self._temp_path = None
        self._worker = None
        self._failed = threading.Event()
        self.status = ""

    def busy(self) -> bool:
        return ((self._worker is not None and self._worker.is_alive())
                or (self._process is not None and self._process.poll() is None))

    def _windows_play(self, volume: int):
        try:
            winsound = import_module("winsound")
            self.status = f"Αναπαραγωγή WAV — {volume}%."
            # SND_MEMORY cannot be used with SND_ASYNC. Blocking here keeps
            # the bytes alive while the GUI thread remains responsive.
            winsound.PlaySound(scaled_wav(self.path, volume),
                               winsound.SND_MEMORY | winsound.SND_NODEFAULT)
            self.status = f"Αναπαραγωγή WAV ολοκληρώθηκε — {volume}%."
        except (ImportError, OSError, RuntimeError, ValueError, wave.Error, EOFError) as error:
            self.status = f"Αποτυχία WAV: {error}. Εναλλακτικός ήχος συστήματος."
            self._failed.set()

    def _remove_temp(self):
        if self._temp_path is not None:
            self._temp_path.unlink(missing_ok=True)
            self._temp_path = None

    def play(self, volume: int = DEFAULT_VOLUME) -> bool:
        volume = parse_size(volume, DEFAULT_VOLUME, 0, 100)
        if self.busy():
            return True
        self._failed.clear()
        if self._process is not None:
            self._process = None
            self._remove_temp()
        if volume == 0:
            self.status = "Σίγαση (0%)."
            return True
        if sys.platform == "win32":
            self.status = "Έναρξη αναπαραγωγής WAV…"
            self._worker = threading.Thread(target=self._windows_play,
                                            args=(volume,), daemon=True)
            self._worker.start()
            return True
        if sys.platform.startswith("linux"):
            players = [executable for name in ("paplay", "pw-play", "aplay")
                       if (executable := shutil.which(name)) is not None]
            if players:
                try:
                    data = scaled_wav(self.path, volume)
                    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as file:
                        self._temp_path = Path(file.name)
                        file.write(data)
                    for executable in players:
                        try:
                            self._process = subprocess.Popen(
                                [executable, str(self._temp_path)],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL,
                            )
                            self.status = f"Αναπαραγωγή WAV — {volume}%."
                            return True
                        except OSError:
                            continue
                except (OSError, ValueError, wave.Error, EOFError):
                    pass
                self._remove_temp()
        self.status = "Δεν βρέθηκε μηχανισμός WAV. Εναλλακτικός ήχος συστήματος."
        return False

    def poll_failed(self) -> bool:
        """Reap the Linux child and report asynchronous failures once."""
        if self._failed.is_set():
            self._failed.clear()
            return True
        if self._process is None:
            return False
        status = self._process.poll()
        if status is None:
            return False
        self._process = None
        self._remove_temp()
        if status:
            self.status = f"Αποτυχία WAV (κωδικός {status}). Εναλλακτικός ήχος συστήματος."
        else:
            self.status = "Αναπαραγωγή WAV ολοκληρώθηκε."
        return status != 0

    def close(self):
        if self._worker is not None and self._worker.is_alive():
            self._worker.join(timeout=0.25)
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
        self._remove_temp()
