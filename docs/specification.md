# School Timer — functional specification

## Purpose
A lightweight desktop utility for teachers that displays countdowns on top of existing applications without obstructing the mouse or keyboard.

## Overlay behavior
- Timers stay above other ordinary application windows. Timer overlays are transparent, do not accept focus, and pass mouse input through to the underlying application.
- Control is via the notification-area (system tray) icon, not the timer overlay.
- Timers start immediately after selection.
- Multiple individual timers form a list anchored at the bottom right of the screen. Each uses a randomly selected available color from the palette, avoiding duplicate active colors while possible.
- A single group timer is shown large at the **top center** of the screen. Starting another group timer replaces the current one.
- Both timer overlays default to 75% opacity (25% transparency of the drawn digits, outline and shadow); a shared adjustable opacity setting is persisted and applies to active and new timers.
- Both overlay types display large, bold, tabular `MM:SS` digits with a thin black outline and soft dark shadow extending 3 logical pixels beyond the outline in every direction (no offset); no visible rectangular background or frame. This maintains legibility over light and dark content. Digit cells and the baseline stay fixed throughout the countdown; the timer keeps its initial frame even when minutes decrease from three digits to two.
- Individual and group font sizes are independently configurable from 2% to 35% of the shorter side of the primary screen (full geometry, not the available desktop area), defaulting to 4% and 9%. Active timers adapt to screen geometry changes and settings changes. The font is reduced only if needed to fit the available screen width.
- On natural expiration, play a soft sound. Individual timers slide off the right edge; remaining individual timers reposition downward. Exact animation duration and group-expiration visuals are to be agreed.

## System tray menu
- Προσθήκη ατομικού (Add individual)
- Προσθήκη ομαδικού (Add group)
- Ρυθμίσεις (Settings)

Both Add submenus provide initial duration presets in minutes: 1, 2, 3, 4, 5, 7, 8, 10, 15, 20, 30. All eleven are available in Settings; existing saved selections remain unchanged. Existing timers of the corresponding type are listed after the presets and before `Προσαρμογή…` (Custom…). Selecting an active timer removes it. Custom opens a dialog requesting minutes and starts the chosen timer after confirmation. The settings dialog allows the user to configure a single shared list of visible duration presets (Γρήγορη Πρόσβαση) for both timer types and independently configure their percentage sizes. It also provides a shared opacity slider and an alert volume slider (0–100%; initial value 35%, 0% is silent). A sound-test button plays the same tone used at expiration, without starting a timer, using the current slider value before saving, with playback status. Both the sound-test button and its status text are horizontally centered on separate rows. The saved volume applies to natural expiration; only WAV amplitude changes, not the system mixer. The system beep fallback has system-controlled volume and is not triggered when the requested volume is zero. Existing separate preset lists migrate to their union; existing pixel sizes migrate to the nearest allowed percentage of the current primary screen’s shorter side. Settings is a separate top-level window with the School Timer application icon in the taskbar. Its visual style follows the School Intercom UI guide: a blue-gray background, white rounded cards, enlarged system typography, blue checkboxes and sliders, a blue Save button and a white Cancel button on the far right. The Minutes label aligns vertically with the first checkbox row; only the settings window receives this style.

## Identity and distribution
- Display name: **School Timer**.
- Windows executable: `SchTimer.exe`; versioned installer: `SchTimer-Setup-X.Y.Z.exe`.
- Approved application icon: a rounded square with a dark forest-green background, a white 270° circular ring, and a light-green filled upper-right quarter sector. Use precise geometric outlines, a uniform ring thickness, and narrow gaps between the ring and sector.
- Approved system tray icon: the same ring and quarter-sector silhouette on a transparent background, using green rather than monochrome black/white. Use a darker green palette on a light taskbar and a lighter green palette on a dark taskbar, selected automatically. On Windows, visible vs hidden tray placement is a user-controlled taskbar setting; document how to pin the icon in the visible area. Tune the gaps and stroke thickness for readability at 16×16 pixels. Production application SVG/PNG/ICO and two SVG/PNG tray variants are included in the initial implementation. The green shades are the initial implementation palette and may be refined after real tray testing.
- Windows installer: Inno Setup, Greek UI following School Intercom, machine-wide Program Files installation with administrator privileges, no activation or enrollment keys. On an existing installation offer upgrade/reinstallation or removal, preserving per-user QSettings. Common Start Menu, optional desktop and logon shortcuts. Increment the patch component from the last successful installer build unless an explicit version is provided. Default first build: 0.1.0.
- Windows desktop support and an installer are required. Linux support should be investigated and documented, especially under Wayland.

## Technical approach
Python 3.11+, PySide6/Qt for UI, separate countdown domain logic with a monotonic clock, platform-specific integration where necessary, pytest, PyInstaller and Inno Setup. The initial implementation uses Python 3.11+, PySide6/Qt, monotonic countdowns, persistent QSettings, and pytest-compatible unittest tests. Only PySide6-Essentials is required: expiration audio uses PCM WAV playback (standard-library winsound on Windows; an available system audio command on Linux), with a system beep fallback. Qt Multimedia and FFmpeg are not required. PyInstaller single-file packaging and Inno Setup source are provided; validate compilation and native platform behavior on Windows.

## Open decisions
- Exact overlay font, individual color palette and animation timing.
- Multi-monitor placement, fullscreen behavior, startup options and settings persistence.
- Group expiration effects, sound assets and behavior when the system sleeps.
- Installer details and real 16×16 tray visibility validation.

## Acceptance testing in later PRs
Test timer creation, concurrent countdowns, replacement of group timers, removal via menus, custom values, settings, expiration, sound, overlay focus/click-through, layout and DPI, and Windows installation/update/uninstallation. Run actual Windows integration tests before declaring Windows support complete.

