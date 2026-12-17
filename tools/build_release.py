"""Build the standalone Windows app and Inno Setup installer."""
import argparse
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src" / "sch_timer" / "assets"
STATE = ROOT / ".installer-version"
FIRST_VERSION = "0.1.0"


def version_parts(value: str) -> tuple[int, int, int]:
    if not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", value):
        raise ValueError(f"Expected X.Y.Z version: {value!r}")
    parts = tuple(map(int, value.split(".")))
    if any(n > 65535 for n in parts):
        raise ValueError("Each version component must be in 0..65535")
    return parts


def next_version(state: Path, explicit: str = "") -> str:
    if explicit:
        version_parts(explicit)
        return explicit
    if not state.exists():
        return FIRST_VERSION
    major, minor, patch = version_parts(state.read_text(encoding="utf-8").strip())
    result = f"{major}.{minor}.{patch + 1}"
    version_parts(result)
    return result


def record_version(state: Path, version: str) -> None:
    version_parts(version)
    # Only replace the previous state after a successful installer build.
    fd, filename = tempfile.mkstemp(prefix=state.name + ".", dir=state.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            file.write(version + "\n")
        os.replace(filename, state)
    finally:
        Path(filename).unlink(missing_ok=True)


def find_iscc(explicit: str = "") -> Path:
    if explicit:
        path = Path(explicit).resolve()
        if path.is_file():
            return path
        raise FileNotFoundError(path)
    found = shutil.which("ISCC.exe")
    if found:
        return Path(found)
    for name in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        base = os.environ.get(name)
        if not base:
            continue
        for version in ("7", "6"):
            root = Path(base)
            if name == "LOCALAPPDATA":
                root /= "Programs"
            path = root / ("Inno Setup " + version) / "ISCC.exe"
            if path.is_file():
                return path
    raise FileNotFoundError("Inno Setup 6.5+ / 7 not found; supply --iscc")


def wizard_images(directory: Path) -> None:
    from PIL import Image
    icon = Image.open(ASSETS / "app.png").convert("RGBA")
    for filename, size, logo_size in (
        ("timer-header.bmp", (55, 58), 48),
        ("timer-wizard.bmp", (164, 314), 120),
    ):
        canvas = Image.new("RGB", size, "#eeeeee")
        logo = icon.resize((logo_size, logo_size), Image.Resampling.LANCZOS)
        canvas.paste(logo, ((size[0] - logo_size) // 2, (size[1] - logo_size) // 2), logo)
        canvas.save(directory / filename)
    shutil.copyfile(ASSETS / "app.ico", directory / "app.ico")


def executable_version(path: Path, version: str) -> None:
    parts = (*version_parts(version), 0)
    path.write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={parts}, prodvers={parts},
      mask=0x3f, flags=0x0, OS=0x4, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('CompanyName', 'O kirios Kliklikos'),
    StringStruct('FileDescription', 'School Timer'),
    StringStruct('FileVersion', '{version}'),
    StringStruct('InternalName', 'SchTimer'),
    StringStruct('OriginalFilename', 'SchTimer.exe'),
    StringStruct('ProductName', 'School Timer'),
    StringStruct('ProductVersion', '{version}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])])
""", encoding="utf-8")


def require_greek_translation(installer_dir: Path) -> Path:
    """The repository's Greek language must be present before building."""
    path = installer_dir / "Greek.isl"
    if not path.is_file():
        raise FileNotFoundError("Λείπει το installer/Greek.isl — ανακτήστε το από το repository.")
    return path


def build(version: str, iscc: Path, output: Path, workspace: Path) -> Path:
    require_greek_translation(ROOT / "installer")
    stage = workspace / "payload"
    stage.mkdir()
    wizard_images(stage)
    version_file = workspace / "version-info.txt"
    executable_version(version_file, version)
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--onefile", "--windowed", "--name", "SchTimer", "--noupx",
        "--distpath", str(stage), "--workpath", str(workspace / "pyi"),
        "--specpath", str(workspace), "--paths", str(ROOT / "src"),
        "--icon", str(ASSETS / "app.ico"), "--version-file", str(version_file),
        "--add-data", f"{ASSETS}{os.pathsep}sch_timer/assets",
        "--hidden-import", "winsound", "--hidden-import", "PySide6.QtSvg",
        str(ROOT / "installer" / "launcher.py"),
    ], cwd=ROOT, check=True)
    subprocess.run([
        str(iscc), f"/DAppVersion={version}", f"/DSourceDir={stage}",
        f"/O{workspace}", str(ROOT / "installer" / "sch-timer.iss"),
    ], cwd=ROOT, check=True)
    filename = f"SchTimer-Setup-{version}.exe"
    installer = workspace / filename
    if not installer.is_file() or installer.stat().st_size == 0:
        raise RuntimeError("Installer output missing after ISCC")
    output.mkdir(parents=True, exist_ok=True)
    target = output / filename
    os.replace(installer, target)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default="", help="Explicit X.Y.Z version")
    parser.add_argument("--iscc", default="", help="Path to ISCC.exe")
    args = parser.parse_args()
    if sys.platform != "win32" or platform.machine().lower() not in ("amd64", "x86_64"):
        parser.error("Build requires Windows and x64 Python")
    import msvcrt
    root = ROOT / "build"
    root.mkdir(exist_ok=True)
    # Serialize version selection/build/recording in this checkout.
    with (root / "installer.lock").open("a+b") as lock:
        if lock.tell() == 0:
            lock.write(b"0")
            lock.flush()
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            parser.error("Another installer build is already running")
        try:
            version = next_version(STATE, args.version)
            iscc = find_iscc(args.iscc)
            print(f"Building School Timer {version}", flush=True)
            with tempfile.TemporaryDirectory(prefix="release-", dir=root) as work:
                output = build(version, iscc, ROOT / "dist", Path(work))
                record_version(STATE, version)
            print(output)
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
