"""Non-blocking WAV alerts without Qt Multimedia or FFmpeg."""
from array import array
from importlib import import_module
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import wave


def pcm_for_device(path: Path, rate: int, channels: int) -> bytes:
    """Convert our mono 16-bit WAV to the default device's PCM format."""
    with wave.open(str(path), "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise ValueError("Expected mono 16-bit PCM WAV")
        source_rate = wav.getframerate()
        samples = array("h")
        samples.frombytes(wav.readframes(wav.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()
    result = array("h")
    if not samples:
        return b""
    for i in range(round(len(samples) * rate / source_rate)):
        index = i * source_rate / rate
        left = min(int(index), len(samples) - 1)
        right = min(left + 1, len(samples) - 1)
        fraction = index - left
        sample = round(samples[left] + (samples[right] - samples[left]) * fraction)
        result.extend([sample] * channels)
    return result.tobytes()


class SoundPlayer:
    """Play via the default audio output; report failures for the GUI fallback."""

    def __init__(self, path: Path):
        self.path = path
        self._process = None
        self._worker = None
        self._failed = threading.Event()
        self.status = ""

    def _windows_play(self):
        try:
            sd = import_module("sounddevice")
            device = sd.query_devices(kind="output")
            rate = round(device["default_samplerate"])
            channels = min(2, int(device["max_output_channels"]))
            if channels < 1:
                raise RuntimeError("No output channels")
            pcm = pcm_for_device(self.path, rate, channels)
            if not pcm:
                raise RuntimeError("Empty WAV")
            with sd.RawOutputStream(samplerate=rate, channels=channels,
                                    dtype="int16") as stream:
                self.status = f"PortAudio: {device['name']} — αναπαραγωγή."
                stream.write(pcm)
            self.status = f"PortAudio: {device['name']} — ολοκληρώθηκε."
            return
        except Exception as error:
            reason = str(error)
        # Keep a synchronous native fallback inside this worker. In contrast
        # to an asynchronous PlaySound call, failures can be reported here.
        try:
            winsound = import_module("winsound")
            self.status = f"PortAudio: {reason}. Δοκιμή winsound…"
            winsound.PlaySound(str(self.path), winsound.SND_FILENAME | winsound.SND_NODEFAULT)
            self.status = f"winsound: ολοκληρώθηκε (PortAudio: {reason})."
        except (ImportError, OSError, RuntimeError) as error:
            self.status = f"Ήχος WAV: {reason}; winsound: {error}. Εναλλακτικός ήχος συστήματος."
            self._failed.set()

    def play(self) -> bool:
        if sys.platform == "win32":
            if self._worker is not None and self._worker.is_alive():
                return True
            self._failed.clear()
            self.status = "Έναρξη δοκιμής WAV…"
            self._worker = threading.Thread(target=self._windows_play, daemon=True)
            self._worker.start()
            return True
        if sys.platform.startswith("linux"):
            if self._process is not None and self._process.poll() is None:
                return True
            self._process = None
            for name in ("paplay", "pw-play", "aplay"):
                executable = shutil.which(name)
                if executable is None:
                    continue
                try:
                    self._process = subprocess.Popen(
                        [executable, str(self.path)],
                        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    self.status = f"{name}: αναπαραγωγή WAV."
                    return True
                except OSError:
                    continue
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
