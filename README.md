# School Timer
Transparent desktop countdown timers for schools.

School Timer is a desktop utility for individual and group countdowns that remain visible without interrupting classroom work.

- [Functional specification](docs/specification.md)
- [Development workflow](AGENTS.md)

## Status
First functional source version: individual and group countdowns, transparent overlays, system tray controls, persistent settings, adaptive green tray icon and original expiration tone. A Windows installer build is available; native Windows installation and behavior require validation.

## Development
Python 3.11 or newer is required. Create a virtual environment and install the development dependencies:

```sh
python -m venv .venv
# Activate the virtual environment before running the following commands.
python -m pip install -e ".[dev]"
python -m pytest
python -m sch_timer
```

Use the tray icon to manage the timers. In Windows, drag the School Timer icon from the hidden-icons popup onto the visible notification area, or enable it in Settings → Personalization → Taskbar → Other system tray icons. Windows controls this placement. The graphical application requires PySide6-Essentials and a desktop system tray. On Windows the WAV sound uses the standard Python winsound module on the Windows default audio output; on Linux it uses an available native audio command (paplay, pw-play, aplay). A system beep is the fallback if WAV playback fails. Settings include shared duration presets for both timer types, independent font sizes (2–35% of the shorter primary screen side), a sound-test button that uses the actual expiration sound, a saved alert volume slider (0–100%, default 35%, 0% mutes alerts), and adjustable opacity (default 75% opaque). The test uses the current slider value before saving. This changes only the WAV amplitude, not the Windows mixer or other applications; a fallback system beep uses the operating system's own volume. If playback is inaudible, check the School Timer application volume and output routing in the Windows mixer. No Qt Multimedia or FFmpeg dependency is required.

For icon/sound regeneration, install the optional `assets` extra and run `python tools/generate_assets.py`.

Windows is the required target. Linux support is best effort; in particular, Wayland may not honor global placement, always-on-top, or click-through requests from Qt. See [manual checks](docs/manual-testing.md).


## Windows installer

Install x64 Python 3.11+ and Inno Setup 6.5 or later (6/7). From the repository in Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[installer]"
powershell -ExecutionPolicy Bypass -File tools\build_release.ps1
```

The output is `dist/SchTimer-Setup-0.1.0.exe` on the first successful build. Subsequent builds increment the patch component automatically; specify `-Version 1.2.3` to override. See [installer guide](docs/installer.md) for options, versioning and Windows acceptance checks.
