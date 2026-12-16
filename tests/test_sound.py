import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from sch_timer.sound import SoundPlayer


class SoundTests(unittest.TestCase):
    def setUp(self):
        self.sound = SoundPlayer(Path("expire.wav"))

    @patch("sch_timer.sound.sys.platform", "win32")
    @patch("sch_timer.sound.import_module")
    def test_windows_uses_async_native_wav(self, load):
        native = load.return_value
        native.SND_FILENAME = 1
        native.SND_ASYNC = 2
        native.SND_NODEFAULT = 4
        self.assertTrue(self.sound.play())
        load.assert_called_once_with("winsound")
        native.PlaySound.assert_called_once_with("expire.wav", 7)

    @patch("sch_timer.sound.sys.platform", "win32")
    @patch("sch_timer.sound.import_module")
    def test_windows_failure_requests_fallback(self, load):
        load.return_value.SND_FILENAME = 1
        load.return_value.SND_ASYNC = 2
        load.return_value.SND_NODEFAULT = 4
        load.return_value.PlaySound.side_effect = RuntimeError
        self.assertFalse(self.sound.play())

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
