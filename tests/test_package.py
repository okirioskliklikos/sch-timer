import unittest

from sch_timer import APP_NAME


class PackageTest(unittest.TestCase):
    def test_application_name(self):
        self.assertEqual(APP_NAME, "School Timer")
