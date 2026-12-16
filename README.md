# School Timer
Transparent desktop countdown timers for schools.

School Timer is a desktop utility for individual and group countdowns that remain visible without interrupting classroom work.

- [Functional specification](docs/specification.md)
- [Development workflow](AGENTS.md)

## Status
First functional source version: individual and group countdowns, transparent overlays, system tray controls, persistent settings, adaptive green tray icon and original expiration tone. The Windows installer and native Windows behavior still require a dedicated implementation/verification PR.

## Development
Python 3.11 or newer is required. Create a virtual environment and install the development dependencies:

```sh
python -m venv .venv
# Activate the virtual environment before running the following commands.
python -m pip install -e ".[dev]"
python -m pytest
python -m sch_timer
```

Use the tray icon to manage the timers. In Windows, drag the School Timer icon from the hidden-icons popup onto the visible notification area, or enable it in Settings → Personalization → Taskbar → Other system tray icons. Windows controls this placement. The graphical application requires PySide6-Essentials and a desktop system tray. On Windows the WAV sound uses sounddevice/PortAudio on the default Windows WASAPI output (or a user-selected output endpoint), with winsound as a fallback; on Linux it uses an available native audio command (paplay, pw-play, aplay). A system beep is the fallback. Settings include a sound-test button that uses the actual expiration sound, and adjustable opacity (default 75% opaque). The sound test displays playback backend/device or errors. Select and test a different Windows device directly in Settings; the selected device is saved only when committing settings. No Qt Multimedia or FFmpeg dependency is required.

For icon/sound regeneration, install the optional `assets` extra and run `python tools/generate_assets.py`.

Windows is the required target. Linux support is best effort; in particular, Wayland may not honor global placement, always-on-top, or click-through requests from Qt. See [manual checks](docs/manual-testing.md).
