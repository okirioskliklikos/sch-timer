import unittest
from unittest.mock import Mock, patch
from sch_timer.windows_identity import APP_USER_MODEL_ID, set_windows_app_identity


class IdentityTests(unittest.TestCase):
    @patch("sch_timer.windows_identity.sys.platform", "win32")
    @patch("sch_timer.windows_identity.ctypes.windll", create=True)
    def test_sets_app_model_id(self, windll):
        function = windll.shell32.SetCurrentProcessExplicitAppUserModelID
        function.return_value = 0
        self.assertTrue(set_windows_app_identity())
        function.assert_called_once_with(APP_USER_MODEL_ID)

    @patch("sch_timer.windows_identity.sys.platform", "linux")
    def test_non_windows(self):
        self.assertFalse(set_windows_app_identity())
