"""Tray theme detection. Windows uses the taskbar/system theme, not app theme."""
import sys


def light_taskbar(fallback: bool) -> bool:
    if sys.platform != "win32":
        return fallback
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
            return bool(winreg.QueryValueEx(key, "SystemUsesLightTheme")[0])
    except OSError:
        return fallback
