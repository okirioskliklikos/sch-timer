# School Timer
Transparent desktop countdown timers for schools.

School Timer is a desktop utility for individual and group countdowns that remain visible without interrupting classroom work.

- [Functional specification](docs/specification.md)
- [Development workflow](AGENTS.md)

## Status
Initial project skeleton. The timer UI, system tray and Windows installer are not yet implemented.

## Development
Python 3.11 or newer is the proposed baseline. Create a virtual environment and install the development dependencies:

```sh
python -m venv .venv
# Activate the virtual environment before running the following commands.
python -m pip install -e ".[dev]"
python -m pytest
```

Windows is the required target. Linux support will be evaluated separately, including compositor constraints.
