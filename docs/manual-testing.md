# Initial desktop verification (PR #2)

Install Python 3.11+ and dependencies in a virtual environment:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe -m sch_timer
```

On Linux activate the environment and use `python` for the same commands.

## Windows 10/11 manual checks — repeat after the sound/opacity update

1. Confirm the green School Timer icon appears in the notification area. If hidden, drag it from the popup to the visible tray or enable it in Windows Taskbar settings → Other system tray icons. Right-click it; verify both Add menus, Settings and Exit.
2. Select 1, 2 and 3 minutes individually. Confirm immediate start, unique colors, bottom-right placement, newer timer above older timers, and large, bold outlined digits.
3. Switch between a dark and a light application behind the overlays. Confirm text legibility, no rectangular background, and mouse/keyboard input reaches the underlying window; the timers must not appear in Alt+Tab.
4. Start a 5-minute group timer. Verify top-center placement and simultaneous individual countdowns. Start a second group timer; verify replacement without a completion sound.
5. Open each Add submenu and verify active timers appear between presets and Custom. Remove one individual and the group timer; verify manual removal is silent.
6. Select a custom duration, cancel the dialog, then select and confirm a duration. Verify invalid input cannot be accepted.
7. Open Settings; verify the green School Timer icon appears in its taskbar button, then click Δοκιμή ήχου. The same WAV used for natural expiration should play without waiting. If inaudible, try another output in the device dropdown, starting with the WASAPI endpoints; test without saving, then save the audible choice. Note the playback status and device name or error displayed, then check the selected output device and Windows volume mixer (including system sounds and Python, when present). A reported playback start is not proof of audible output. Let two individual timers expire, including simultaneous expiration. Verify sound, slide to the right, and remaining timers repositioning downward. Verify a group timer disappears at expiration.
8. Change presets and sizes independently. Confirm the initial 75% opacity allows underlying windows to show through; set it to 50% and to 100%, and verify all current and new timers follow the setting. Confirm changes immediately, exit/restart, and verify settings persist; cancel should leave them unchanged.
9. Switch Windows system theme between light and dark. Within two seconds check the tray icon adapts and remains legible at native size, including hidden notification-area icons.
10. Test display scale (100%, 125%, 150%), taskbar positions, primary screen changes and ordinary maximized applications. Native fullscreen, sleep/resume, secondary displays, Wayland and multi-monitor placement are not yet guaranteed.
11. Exit via the tray; no overlay should remain.

## Implementation limitations

- Primary screen available work area is used; multiple-monitor selection and an overflow policy for very many timers remain open.
- Default sizes are 43 and 96 logical pixels, individual and group; animation duration is 240 ms. These are initial values for validation.
- Windows taskbar theme uses SystemUsesLightTheme. Linux falls back to the Qt palette; compositor behavior needs testing.
- Natural expiration uses an original two-note WAV tone (560 ms), played in a worker on the selected Windows output (default: WASAPI where available) via sounddevice/PortAudio (winsound fallback), or by an available Linux system audio player (paplay, pw-play, aplay). If native playback fails or is unavailable, the system beep is used. Simultaneous expiration plays one tone. Neither Qt Multimedia nor FFmpeg is required. Re-run pip install after updating the PR to install the small Windows-only sounddevice dependency.
- Installer, single-instance protection, startup options, Windows GUI testing, and Wayland validation are deferred.
