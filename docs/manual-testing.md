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
2. Select 1, 2 and 3 minutes individually. Confirm immediate start, unique colors, bottom-right placement, newer timer above older timers, and large, bold outlined digits with a centered soft shadow extending 3 logical pixels around them, with no offset. Watch several second changes and confirm the unchanged digits and colon never shift horizontally or vertically. Start a custom 100-minute timer and verify its frame does not move at 99:59.
3. Switch between a dark and a light application behind the overlays. Confirm text legibility, no rectangular background, and mouse/keyboard input reaches the underlying window; the timers must not appear in Alt+Tab.
4. Start a 5-minute group timer. Verify top-center placement and simultaneous individual countdowns. Start a second group timer; verify replacement without a completion sound.
5. Open each Add submenu and verify active timers appear between presets and Custom. Remove one individual and the group timer; verify manual removal is silent.
6. Select a custom duration, cancel the dialog, then select and confirm a duration. Verify invalid input cannot be accepted.
7. Open Settings; verify the green School Timer icon appears in its taskbar button, then click Δοκιμή ήχου. Verify the sound-test button and playback status are horizontally centered on separate rows. The same WAV used for natural expiration should play without waiting. Compare 10%, 35% and 100% without saving; verify 0% is silent. Save 25%, reopen Settings and verify it persists. Change to 70%, cancel and verify 25% remains saved. If inaudible, check the School Timer application stream in the Windows volume mixer (including its volume and output routing). A reported playback start or completion is not proof of audible output. Let two individual timers expire, including simultaneous expiration. Verify sound, slide to the right, and remaining timers repositioning downward. Verify a group timer disappears at expiration.
8. Confirm the School Intercom-style cards and controls, the Minutes label centered vertically on the first checkbox row, and Cancel at the right of Save. Verify that Γρήγορη Πρόσβαση offers 1, 2, 3, 4, 5, 7, 8, 10, 15, 20, 30 minutes. Change the shared Γρήγορη Πρόσβαση presets and verify both menus show the same selected times (including none). Change individual and group sizes independently from 2% to 35%; confirm percentage labels and immediate resizing after saving. Confirm the initial 75% opacity allows underlying windows to show through; set it to 50% and to 100%, and verify all current and new timers follow the setting. Confirm changes immediately, exit/restart, and verify settings persist; cancel should leave them unchanged.
9. Switch Windows system theme between light and dark. Within two seconds check the tray icon adapts and remains legible at native size, including hidden notification-area icons.
10. Test display scale (100%, 125%, 150%), resolution/orientation changes (e.g. 1920×1080 and 1080×1920), verify size uses the shorter full screen side and long timers fit the available width at 35%, taskbar positions, primary screen changes and ordinary maximized applications. Native fullscreen, sleep/resume, secondary displays, Wayland and multi-monitor placement are not yet guaranteed.
11. Exit via the tray; no overlay should remain.

## Implementation limitations

- Primary screen available work area is used; multiple-monitor selection and an overflow policy for very many timers remain open.
- Default sizes are 4% and 9% of the shorter screen side, individual and group; animation duration is 240 ms. On upgrade from PR #2 verify old preset lists are combined and old pixel sizes are converted once to the nearest percentage (2–35%).
- Windows taskbar theme uses SystemUsesLightTheme. Linux falls back to the Qt palette; compositor behavior needs testing.
- Natural expiration uses an original two-note WAV tone (560 ms), with amplitude scaled to the saved volume, played in a worker using winsound on Windows, or by an available Linux system audio player (paplay, pw-play, aplay). If native playback fails or is unavailable, the system beep is used at the system-controlled volume. Zero volume intentionally skips playback and fallback. Simultaneous expiration plays one tone. Neither Qt Multimedia, PortAudio nor FFmpeg is required.
- Installer, single-instance protection, startup options, Windows GUI testing, and Wayland validation are deferred.
