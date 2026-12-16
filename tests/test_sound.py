import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch
from sch_timer.sound import SoundPlayer, enumerate_outputs, choose_output


class SoundTests(unittest.TestCase):
    def setUp(self):
        self.sound = SoundPlayer(Path("expire.wav"))

    def test_device_pcm_resampling(self):
        from array import array
        from sch_timer.sound import pcm_for_device
        asset = Path(__file__).parents[1] / "src/sch_timer/assets/expire.wav"
        data = pcm_for_device(asset, 48000, 2)
        samples = array("h")
        samples.frombytes(data)
        self.assertEqual(len(samples), round(.56 * 48000) * 2)
        self.assertEqual(samples[::2], samples[1::2])
        self.assertGreater(max(samples), 10000)

    @patch("sch_timer.sound.sys.platform", "win32")
    @patch("sch_timer.sound.pcm_for_device", return_value=b"1234")
    @patch("sch_timer.sound.import_module")
    def test_windows_uses_portaudio_default_output(self, load, pcm):
        native = load.return_value
        native.query_devices.return_value = [
            {"default_samplerate": 44100, "max_output_channels": 2,
             "name": "Speakers", "hostapi": 0},
            {"default_samplerate": 48000, "max_output_channels": 2,
             "name": "Headphones", "hostapi": 1},
        ]
        native.query_hostapis.return_value = [
            {"name": "MME", "default_output_device": 0},
            {"name": "Windows WASAPI", "default_output_device": 1},
        ]
        native.default.device = (0, 0)
        self.assertTrue(self.sound.play())
        self.sound._worker.join(timeout=2)
        load.assert_called_once_with("sounddevice")
        pcm.assert_called_once_with(Path("expire.wav"), 48000, 2)
        native.RawOutputStream.assert_called_once_with(
            device=1, samplerate=48000, channels=2, dtype="int16")
        native.RawOutputStream.return_value.__enter__.return_value.write.assert_called_once_with(b"1234")
        self.assertIn("Headphones", self.sound.status)
        self.assertFalse(self.sound.poll_failed())

    def devices(self):
        sd = MagicMock()
        sd.query_devices.return_value = [
            {"default_samplerate": 44100, "max_output_channels": 2,
             "name": "Speakers", "hostapi": 0},
            {"default_samplerate": 48000, "max_output_channels": 2,
             "name": "Speakers", "hostapi": 1},
            {"default_samplerate": 48000, "max_output_channels": 0,
             "name": "Microphone", "hostapi": 1},
        ]
        sd.query_hostapis.return_value = [
            {"name": "MME", "default_output_device": 0},
            {"name": "Windows WASAPI", "default_output_device": 1},
        ]
        sd.default.device = (0, 0)
        return sd

    def test_output_choices_and_persisted_selection(self):
        sd = self.devices()
        outputs = enumerate_outputs(sd)
        self.assertEqual(len(outputs), 2)
        self.assertEqual(outputs[0].index, 1)
        self.assertEqual(choose_output(sd, "").index, 1)
        self.assertEqual(choose_output(sd, outputs[1].key).index, 0)
        self.assertNotEqual(outputs[0].key, outputs[1].key)
        with self.assertRaises(RuntimeError):
            choose_output(sd, "no longer available")

    @patch("sch_timer.sound.sys.platform", "win32")
    @patch("sch_timer.sound.pcm_for_device", return_value=b"1234")
    @patch("sch_timer.sound.import_module")
    def test_selected_output_is_actually_used(self, load, pcm):
        native = self.devices()
        load.return_value = native
        chosen = enumerate_outputs(native)[1]
        self.assertTrue(self.sound.play(chosen.key, testing=True))
        self.sound._worker.join(timeout=2)
        native.RawOutputStream.assert_called_once_with(
            device=0, samplerate=44100, channels=2, dtype="int16")
        self.assertIn("MME", self.sound.status)

    @patch("sch_timer.sound.sys.platform", "win32")
    @patch("sch_timer.sound.import_module")
    def test_missing_selected_output_does_not_use_fallback_in_test(self, load):
        load.return_value = self.devices()
        self.assertTrue(self.sound.play("missing", testing=True))
        self.sound._worker.join(timeout=2)
        load.assert_called_once_with("sounddevice")
        self.assertIn("Αποτυχία επιλεγμένης συσκευής", self.sound.status)
        self.assertFalse(self.sound.poll_failed())

    @patch("sch_timer.sound.sys.platform", "win32")
    @patch("sch_timer.sound.import_module")
    def test_portaudio_failure_uses_winsound(self, load):
        native = Mock()
        native.SND_FILENAME = 1
        native.SND_NODEFAULT = 4
        load.side_effect = [ImportError("sounddevice unavailable"), native]
        self.assertTrue(self.sound.play())
        self.sound._worker.join(timeout=2)
        native.PlaySound.assert_called_once_with("expire.wav", 5)
        self.assertIn("winsound", self.sound.status)
        self.assertFalse(self.sound.poll_failed())

    @patch("sch_timer.sound.sys.platform", "win32")
    @patch("sch_timer.sound.import_module", side_effect=ImportError)
    def test_double_failure_reports_once(self, load):
        self.assertTrue(self.sound.play())
        self.sound._worker.join(timeout=2)
        self.assertTrue(self.sound.poll_failed())
        self.assertFalse(self.sound.poll_failed())

    @patch("sch_timer.sound.sys.platform", "linux")
    @patch("sch_timer.sound.shutil.which", return_value=None)
    def test_linux_missing_players(self, _):
        self.assertFalse(self.sound.play())

    @patch("sch_timer.sound.sys.platform", "linux")
    @patch("sch_timer.sound.shutil.which", side_effect=[None, "/usr/bin/pw-play"])
    @patch("sch_timer.sound.subprocess.Popen")
    def test_linux_runs_available_player_and_reaps(self, start, _):
        child = start.return_value
        child.poll.side_effect = [None, 0]
        self.assertTrue(self.sound.play())
        self.assertEqual(start.call_args.args[0], ["/usr/bin/pw-play", "expire.wav"])
        self.assertFalse(self.sound.poll_failed())
        self.assertFalse(self.sound.poll_failed())
        self.assertIsNone(self.sound._process)

    @patch("sch_timer.sound.sys.platform", "linux")
    @patch("sch_timer.sound.shutil.which", return_value="/usr/bin/paplay")
    @patch("sch_timer.sound.subprocess.Popen")
    def test_linux_failure_reported_once(self, start, _):
        start.return_value.poll.return_value = 1
        self.assertTrue(self.sound.play())
        self.assertTrue(self.sound.poll_failed())
        self.assertFalse(self.sound.poll_failed())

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

    def test_close_reaps_running_process(self):
        child = Mock()
        child.poll.return_value = None
        self.sound._process = child
        self.sound.close()
        child.terminate.assert_called_once()
        child.wait.assert_called_once_with(timeout=0.25)
        self.assertIsNone(self.sound._process)

    @patch("sch_timer.sound.sys.platform", "darwin")
    def test_unknown_platform_falls_back(self):
        self.assertFalse(self.sound.play())
