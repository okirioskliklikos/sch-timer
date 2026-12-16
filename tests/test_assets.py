import unittest
import struct
import wave
from pathlib import Path
from xml.etree import ElementTree


class AssetTests(unittest.TestCase):
    assets = Path(__file__).parents[1] / "src/sch_timer/assets"

    def test_svg_valid(self):
        for name in ("app", "tray-dark", "tray-light"):
            with self.subTest(name=name):
                root = ElementTree.parse(self.assets / (name + ".svg")).getroot()
                self.assertEqual(root.attrib["viewBox"], "0 0 100 100")
                self.assertEqual(len(root.findall("{http://www.w3.org/2000/svg}path")), 2)

    def test_raster_exports(self):
        for name in ("app", "tray-dark", "tray-light"):
            self.assertEqual((self.assets / (name + ".png")).read_bytes()[:8],
                             b"\x89PNG\r\n\x1a\n")
        self.assertEqual((self.assets / "app.ico").read_bytes()[:4], b"\x00\x00\x01\x00")

    def test_sound(self):
        with wave.open(str(self.assets / "expire.wav")) as audio:
            self.assertEqual(audio.getnchannels(), 1)
            self.assertLess(audio.getnframes() / audio.getframerate(), .75)
            self.assertGreater(audio.getnframes() / audio.getframerate(), .4)
            samples = struct.unpack('<' + 'h' * audio.getnframes(), audio.readframes(audio.getnframes()))
            self.assertGreater(max(abs(sample) for sample in samples), 10000)
