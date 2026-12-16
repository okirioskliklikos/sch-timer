"""Non-blocking WAV alerts without Qt Multimedia or FFmpeg."""
from array import array
from dataclasses import dataclass
import json
from importlib import import_module
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import wave


@dataclass(frozen=True)
class AudioOutput:
    key: str
    label: str
    index: int
    rate: int
    channels: int
    api: str


def enumerate_outputs(sd) -> list[AudioOutput]:
    devices = sd.query_devices()
    apis = sd.query_hostapis()
    counts = {}
    outputs = []
    for index, device in enumerate(devices):
        channels = min(2, int(device["max_output_channels"]))
        if channels < 1:
            continue
        api = apis[device["hostapi"]]["name"]
        name = device["name"]
        identity = (api, name)
        ordinal = counts.get(identity, 0)
        counts[identity] = ordinal + 1
        key = json.dumps([api, name, ordinal], ensure_ascii=False)
        label = f"{name} — {api}" + (f" ({ordinal + 1})" if ordinal else "")
        outputs.append(AudioOutput(key, label, index,
                                   round(device["default_samplerate"]), channels, api))
    return sorted(outputs, key=lambda item: "WASAPI" not in item.api.upper())


def choose_output(sd, key: str) -> AudioOutput:
    outputs = enumerate_outputs(sd)
    if key:
        for output in outputs:
            if output.key == key:
                return output
        raise RuntimeError("Η επιλεγμένη συσκευή δεν είναι πλέον διαθέσιμη.")
    # Prefer the Windows native shared-mode default endpoint. PortAudio's
    # generic default can point to an older MME endpoint.
    for api in sd.query_hostapis():
        if "WASAPI" in api["name"].upper():
            for output in outputs:
                if output.index == api["default_output_device"]:
                    return output
    default = int(sd.default.device[1])
    for output in outputs:
        if output.index == default:
            return output
    raise RuntimeError("Δεν βρέθηκε προεπιλεγμένη συσκευή εξόδου.")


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

    def busy(self) -> bool:
        return ((self._worker is not None and self._worker.is_alive())
                or (self._process is not None and self._process.poll() is None))

    def output_choices(self):
        if sys.platform != 'win32':
            return None
        try:
            return [(output.key, output.label) for output in enumerate_outputs(import_module('sounddevice'))]
        except Exception as error:
            self.status = f'Αδυναμία ανάγνωσης συσκευών: {error}'
            return []

    def _windows_play(self, device_key: str, testing: bool):
        try:
            sd = import_module("sounddevice")
            output = choose_output(sd, device_key)
            pcm = pcm_for_device(self.path, output.rate, output.channels)
            if not pcm:
                raise RuntimeError("Empty WAV")
            with sd.RawOutputStream(device=output.index, samplerate=output.rate,
                                    channels=output.channels, dtype="int16") as stream:
                self.status = f"{output.label} — αναπαραγωγή."
                underflow = stream.write(pcm)
            self.status = (f"{output.label} — ολοκληρώθηκε."
                           + (" Προειδοποίηση: διακοπή ροής ήχου." if underflow else ""))
            return
        except Exception as error:
            reason = str(error)
        # A device test must not silently play through a different endpoint.
        if device_key and testing:
            self.status = f"Αποτυχία επιλεγμένης συσκευής: {reason}"
            return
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

    def play(self, device_key: str = "", *, testing: bool = False) -> bool:
        if sys.platform == "win32":
            if self._worker is not None and self._worker.is_alive():
                return True
            self._failed.clear()
            self.status = "Έναρξη δοκιμής WAV…"
            self._worker = threading.Thread(target=self._windows_play,
                                            args=(device_key, testing), daemon=True)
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
