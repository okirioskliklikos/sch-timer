import unittest
from sch_timer.settings import Preferences, parse_presets, parse_size, size_pixels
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
        expected = Preferences((2, 5), 6, 11, 85, 25)
        expected.save(store)
        self.assertEqual(Preferences.load(store), expected)

    def test_opacity_default_and_bounds(self):
        store = FakeSettings()
        self.assertEqual(Preferences.load(store).opacity, 75)
        for value, expected in ((10, 25), (120, 100), ("bad", 75), (50, 50)):
            store.setValue("overlay/opacity", value)
            self.assertEqual(Preferences.load(store).opacity, expected)

    def test_volume_default_and_bounds(self):
        store = FakeSettings()
        self.assertEqual(Preferences.load(store).volume, 35)
        for value, expected in ((-10, 0), (120, 100), ("bad", 35), (0, 0), (10, 10)):
            store.setValue("sound/volume", value)
            self.assertEqual(Preferences.load(store).volume, expected)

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

    def test_percentage_defaults_and_bounds(self):
        store = FakeSettings()
        self.assertEqual((Preferences.load(store).individual_size,
                          Preferences.load(store).group_size), (4, 9))
        store.setValue("individual/size_percent", -3)
        store.setValue("group/size_percent", 80)
        prefs = Preferences.load(store)
        self.assertEqual((prefs.individual_size, prefs.group_size), (2, 35))

    def test_size_uses_short_side_in_either_orientation(self):
        for width, height in ((1920, 1080), (1080, 1920)):
            self.assertEqual(size_pixels(4, width, height), 43)
            self.assertEqual(size_pixels(9, width, height), 97)
            self.assertEqual(size_pixels(2, width, height), 22)
            self.assertEqual(size_pixels(35, width, height), 378)
        self.assertEqual(size_pixels(10, 3840, 2160), 216)

    def test_legacy_migration_and_new_schema_priority(self):
        store = FakeSettings()
        store.values.update({"individual/presets": "1,5", "group/presets": "5,15",
                             "individual/size": 43, "group/size": 96,
                             "overlay/opacity": 60, "sound/volume": 20})
        prefs = Preferences.load(store, 768)
        self.assertEqual(prefs, Preferences((1, 5, 15), 6, 12, 60, 20))
        prefs.save(store)
        self.assertEqual(Preferences.load(store, 2160), prefs)
        store.setValue("timers/presets", "")
        self.assertEqual(Preferences.load(store).presets, ())

    def test_empty_legacy_lists_stay_empty(self):
        store = FakeSettings()
        store.values.update({"individual/presets": "", "group/presets": ""})
        self.assertEqual(Preferences.load(store).presets, ())

    def test_expanded_presets_roundtrip_and_existing_selection(self):
        expected = (1, 2, 3, 4, 5, 7, 8, 10, 15, 20, 30)
        self.assertEqual(PRESETS, expected)
        store = FakeSettings()
        self.assertEqual(Preferences.load(store).presets, expected)
        store.setValue("timers/presets", "1,5,15")
        self.assertEqual(Preferences.load(store).presets, (1, 5, 15))
        self.assertEqual(parse_presets("30,8,20,8,60"), (8, 20, 30))
        Preferences(presets=(8, 20, 30)).save(store)
        self.assertEqual(Preferences.load(store).presets, (8, 20, 30))
