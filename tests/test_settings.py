import unittest
from sch_timer.settings import Preferences, parse_presets, parse_size
from sch_timer.timers import PRESETS


class FakeSettings:
    def __init__(self):
        self.values = {}

    def value(self, key):
        return self.values.get(key)

    def setValue(self, key, value):
        self.values[key] = value

    def sync(self):
        pass


class SettingsTests(unittest.TestCase):
    def test_default(self):
        self.assertEqual(Preferences.load(FakeSettings()), Preferences())

    def test_roundtrip(self):
        store = FakeSettings()
        expected = Preferences((2, 5), (), 60, 110)
        expected.save(store)
        self.assertEqual(Preferences.load(store), expected)

    def test_preset_parsing(self):
        self.assertEqual(parse_presets("7,1,7,9"), (1, 7))
        self.assertEqual(parse_presets(""), ())
        self.assertEqual(parse_presets(None), PRESETS)
        self.assertEqual(parse_presets("bad"), PRESETS)
        self.assertEqual(parse_presets([1, 15]), (1, 15))

    def test_size_validation(self):
        self.assertEqual(parse_size("invalid", 40, 20, 72), 40)
        self.assertEqual(parse_size(100, 40, 20, 72), 72)
        self.assertEqual(parse_size(0, 40, 20, 72), 20)
