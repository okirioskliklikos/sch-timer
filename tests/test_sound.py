import unittest
from array import array
from io import BytesIO
from pathlib import Path
import sys
import wave
from unittest.mock import Mock, patch
from sch_timer.sound import SoundPlayer, scaled_wav

ASSET = Path(__file__).parents[1] / "src/sch_timer/assets/expire.wav"


def decode(data):
    with wave.open(BytesIO(data), "rb") as wav:
        params = wav.getparams()
        samples = array("h")
        samples.frombytes(wav.readframes(wav.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()
    return params, samples


class SoundTests(unittest.TestCase):
    def setUp(self):
        self.sound = SoundPlayer(ASSET)
        self.addCleanup(self.sound.close)

    def test_scaling_preserves_format_and_duration(self):
        original = decode(ASSET.read_bytes())
        self.assertGreater(max(original[1]), 10000)
        for volume in (0, 1, 35, 100):
            with self.subTest(volume=volume):
                params, samples = decode(scaled_wav(ASSET, volume))
                self.assertEqual(params, original[0])
                self.assertEqual(samples, array("h", (
                    round(sample * volume / 100) for sample in original[1])))

    @patch("sch_timer.sound.sys.platform", "win32")
    @patch("sch_timer.sound.import_module")
    def test_windows_uses_scaled_native_wav(self, load):
        native = load.return_value
        native.SND_MEMORY = 4
        native.SND_NODEFAULT = 2
        self.assertTrue(self.sound.play(24))
        self.sound._worker.join(timeout=2)
        load.assert_called_once_with("winsound")
        native.PlaySound.assert_called_once_with(scaled_wav(ASSET, 24), 6)
        self.assertIn("24%", self.sound.status)
        self.assertFalse(self.sound.poll_failed())

    @patch("sch_timer.sound.sys.platform", "win32")
    @patch("sch_timer.sound.import_module", side_effect=ImportError)
    def test_windows_failure_reports_once(self, load):
        self.assertTrue(self.sound.play())
        self.sound._worker.join(timeout=2)
        self.assertTrue(self.sound.poll_failed())
        self.assertFalse(self.sound.poll_failed())

    @patch("sch_timer.sound.import_module")
    @patch("sch_timer.sound.subprocess.Popen")
    def test_zero_volume_is_successful_silence(self, start, load):
        for platform in ("win32", "linux", "darwin"):
            with patch("sch_timer.sound.sys.platform", platform):
                self.assertTrue(self.sound.play(0))
                self.assertIn("0%", self.sound.status)
                self.assertFalse(self.sound.poll_failed())
        start.assert_not_called()
        load.assert_not_called()

    @patch("sch_timer.sound.sys.platform", "linux")
    @patch("sch_timer.sound.shutil.which", return_value=None)
    def test_linux_missing_players(self, _):
        self.assertFalse(self.sound.play())

    @patch("sch_timer.sound.sys.platform", "linux")
    @patch("sch_timer.sound.shutil.which", side_effect=[None, "/usr/bin/pw-play", None])
    @patch("sch_timer.sound.subprocess.Popen")
    def test_linux_runs_available_player_and_reaps(self, start, _):
        child = start.return_value
        child.poll.side_effect = [None, 0]
        self.assertTrue(self.sound.play(12))
        args = start.call_args.args[0]
        self.assertEqual(args[0], "/usr/bin/pw-play")
        path = Path(args[1])
        self.assertEqual(path.read_bytes(), scaled_wav(ASSET, 12))
        self.assertFalse(self.sound.poll_failed())
        self.assertTrue(path.exists())
        self.assertFalse(self.sound.poll_failed())
        self.assertFalse(path.exists())
        self.assertIsNone(self.sound._process)

    @patch("sch_timer.sound.sys.platform", "linux")
    @patch("sch_timer.sound.shutil.which", return_value="/usr/bin/paplay")
    @patch("sch_timer.sound.subprocess.Popen")
    def test_linux_failure_reported_once(self, start, _):
        start.return_value.poll.return_value = 1
        self.assertTrue(self.sound.play())
        path = self.sound._temp_path
        self.assertTrue(self.sound.poll_failed())
        self.assertFalse(self.sound.poll_failed())
        self.assertFalse(path.exists())

    @patch("sch_timer.sound.sys.platform", "linux")
    @patch("sch_timer.sound.shutil.which", return_value="/usr/bin/paplay")
    @patch("sch_timer.sound.subprocess.Popen")
    def test_linux_does_not_stack_alerts(self, start, _):
        start.return_value.poll.return_value = None
        self.assertTrue(self.sound.play())
        self.assertTrue(self.sound.play())
        start.assert_called_once()

    @patch("sch_timer.sound.sys.platform", "linux")
    @patch("sch_timer.sound.shutil.which", return_value="/usr/bin/paplay")
    @patch("sch_timer.sound.subprocess.Popen", side_effect=OSError)
    def test_linux_spawn_failure(self, start, _):
        self.assertFalse(self.sound.play())
        self.assertEqual(start.call_count, 3)
        self.assertIsNone(self.sound._temp_path)

    @patch("sch_timer.sound.sys.platform", "linux")
    @patch("sch_timer.sound.shutil.which", return_value="/usr/bin/paplay")
    @patch("sch_timer.sound.subprocess.Popen")
    def test_close_reaps_running_process(self, start, _):
        child = start.return_value
        child.poll.return_value = None
        self.assertTrue(self.sound.play())
        path = self.sound._temp_path
        self.sound.close()
        child.terminate.assert_called_once()
        child.wait.assert_called_once_with(timeout=0.25)
        self.assertIsNone(self.sound._process)
        self.assertFalse(path.exists())

    @patch("sch_timer.sound.sys.platform", "darwin")
    def test_unknown_platform_falls_back(self):
        self.assertFalse(self.sound.play())
