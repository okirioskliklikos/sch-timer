"""Set a stable taskbar identity before Qt initializes."""
import ctypes
import sys

APP_USER_MODEL_ID = "OKiriosKliklikos.SchoolTimer"


def set_windows_app_identity() -> bool:
    if sys.platform != "win32":
        return False
    try:
        function = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        function.argtypes = [ctypes.c_wchar_p]
        function.restype = ctypes.c_long
        return function(APP_USER_MODEL_ID) == 0
    except (AttributeError, OSError):
        return False
