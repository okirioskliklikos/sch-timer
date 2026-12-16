# School Timer — functional specification

## Purpose
A lightweight desktop utility for teachers that displays countdowns on top of existing applications without obstructing the mouse or keyboard.

## Overlay behavior
- Timers stay above other ordinary application windows. Timer overlays are transparent, do not accept focus, and pass mouse input through to the underlying application.
- Control is via the notification-area (system tray) icon, not the timer overlay.
- Timers start immediately after selection.
- Multiple individual timers form a list anchored at the bottom right of the screen. Each uses a randomly selected available color from the palette, avoiding duplicate active colors while possible.
- A single group timer is shown large at the center of the screen. Starting another group timer replaces the current one.
- On natural expiration, play a soft sound. Individual timers slide off the right edge; remaining individual timers reposition downward. Exact animation duration and group-expiration visuals are to be agreed.

## System tray menu
- Προσθήκη ατομικού (Add individual)
- Προσθήκη ομαδικού (Add group)
- Ρυθμίσεις (Settings)

Both Add submenus provide initial duration presets in minutes: 1, 2, 3, 4, 5, 7, 10, 15. Existing timers of the corresponding type are listed after the presets and before `Προσαρμογή…` (Custom…). Selecting an active timer removes it. Custom opens a dialog requesting minutes and starts the chosen timer after confirmation. The settings dialog allows the user to configure visible duration presets and timer sizes for each type independently.

## Identity and distribution
- Display name: **School Timer**.
- Proposed Windows executable: `SchTimer.exe`; installer: `SchTimer-Setup.exe`.
- Application icon direction: geometric lines of uniform thickness inside a rounded square; tray symbol monochrome, suitable for light and dark themes. Final artwork is not yet approved.
- Windows desktop support and an installer are required. Linux support should be investigated and documented, especially under Wayland.

## Proposed technical approach (not yet implemented)
Python 3.11+, PySide6/Qt for UI, separate countdown domain logic with a monotonic clock, platform-specific integration where necessary, pytest, PyInstaller and Inno Setup. Final dependencies, packaging and platform behavior will be validated in later PRs.

## Open decisions
- Exact overlay typography, dimensions, opacity, color palette and animations.
- Multi-monitor placement, fullscreen behavior, startup options and settings persistence.
- Group expiration effects, sound assets and behavior when the system sleeps.
- Final icon files and installer details.

## Acceptance testing in later PRs
Test timer creation, concurrent countdowns, replacement of group timers, removal via menus, custom values, settings, expiration, sound, overlay focus/click-through, layout and DPI, and Windows installation/update/uninstallation. Run actual Windows integration tests before declaring Windows support complete.
