"""Release numbering and build assets (no Windows compiler required)."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "build_release", Path(__file__).resolve().parents[1] / "tools" / "build_release.py")
release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release)


class ReleaseTest(unittest.TestCase):
    def test_version_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "version"
            self.assertEqual(release.next_version(state), "0.1.0")
            self.assertEqual(release.next_version(state, "1.5.9"), "1.5.9")
            self.assertFalse(state.exists())  # calculating does not advance state
            release.record_version(state, "1.5.9")
            self.assertEqual(release.next_version(state), "1.5.10")
            self.assertEqual(release.next_version(state), "1.5.10")
            release.record_version(state, "3.0.0")
            self.assertEqual(release.next_version(state), "3.0.1")

    def test_invalid_versions(self):
        for version in ("1", "1.2", "1.2.3.4", "1.2.-1", "1.02.3",
                        "1.2.dev0", "1.2.65536", "1.2.3\n"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                release.version_parts(version)

    def test_corrupted_state_does_not_reset(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "version"
            state.write_text("invalid", encoding="utf-8")
            with self.assertRaises(ValueError):
                release.next_version(state)
            self.assertEqual(release.next_version(state, "1.0.0"), "1.0.0")

    def test_windows_version_resource(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "version.txt"
            release.executable_version(path, "1.10.3")
            content = path.read_text(encoding="utf-8")
            self.assertIn("filevers=(1, 10, 3, 0)", content)
            self.assertIn("StringStruct('ProductVersion', '1.10.3')", content)

    def test_mutex_names_match_installer(self):
        root = release.ROOT
        launcher = (root / "installer/launcher.py").read_text(encoding="utf-8")
        script = (root / "installer/sch-timer.iss").read_text(encoding="utf-8-sig")
        name = launcher.split('MUTEX_NAME = r"')[1].split('"')[0]
        self.assertIn(f"AppMutex={name},Global\\{name}", script)

    def test_greek_translation_checked_before_build(self):
        with tempfile.TemporaryDirectory() as directory:
            from unittest.mock import patch
            root = Path(directory)
            (root / "installer").mkdir()
            with patch.object(release, "ROOT", root), patch.object(release.subprocess, "run") as run:
                with self.assertRaisesRegex(FileNotFoundError, "Greek.isl"):
                    release.build("0.1.0", root / "ISCC.exe", root / "dist", root)
                run.assert_not_called()
            self.assertFalse((root / "payload").exists())

    def test_greek_translation_and_navigation(self):
        root = release.ROOT / "installer"
        language = release.require_greek_translation(root)
        messages = language.read_text(encoding="utf-8-sig")
        self.assertIn("LanguageName=Ελληνικά", messages)
        self.assertIn("LanguageID=$0408", messages)
        self.assertIn("ButtonBack=< &Προηγούμενο", messages)
        self.assertIn("ButtonNext=&Επόμενο >", messages)
        script = (root / "sch-timer.iss").read_text(encoding="utf-8-sig")
        style = (root / "wizard-style.isi").read_text(encoding="utf-8-sig")
        self.assertIn('MessagesFile: "Greek.isl"', script)
        self.assertIn('FileExists(SourcePath + "Greek.isl")', script)
        self.assertIn("WizardForm.BackButton.Caption := '← Προηγούμενο'", style)
        self.assertIn("WizardForm.NextButton.Caption := 'Επόμενο →'", script)
