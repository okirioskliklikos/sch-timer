import unittest
from sch_timer.timers import TimerManager, PALETTE, format_time


class TimerTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.manager = TimerManager(lambda: self.now, lambda colors: colors[0])

    def test_start_and_round_up(self):
        timer = self.manager.start(1)
        self.assertEqual(timer.remaining(self.now), 60)
        self.now += .1
        self.assertEqual(timer.remaining(self.now), 60)
        self.now += 59
        self.assertEqual(timer.remaining(self.now), 1)
        self.now += 1
        self.assertEqual(timer.remaining(self.now), 0)

    def test_individual_order_and_colors(self):
        timers = [self.manager.start(5) for _ in PALETTE]
        self.assertEqual(len({t.color for t in timers}), len(PALETTE))
        self.assertEqual(self.manager.individuals, list(reversed(timers)))
        overflow = self.manager.start(5)
        self.assertIn(overflow.color, PALETTE)
        self.manager.remove(timers[1].id)
        self.assertEqual(self.manager.start(5).color, timers[1].color)

    def test_group_replacement_does_not_remove_individual(self):
        individual = self.manager.start(3)
        old = self.manager.start(1, group=True)
        new = self.manager.start(2, group=True)
        self.assertEqual(self.manager.group, new)
        self.assertFalse(self.manager.remove(old.id))
        self.assertEqual(self.manager.individuals, [individual])

    def test_expire_exactly_once(self):
        one = self.manager.start(1)
        two = self.manager.start(2)
        group = self.manager.start(1, group=True)
        self.now += 60
        self.assertCountEqual(self.manager.expire(), [one, group])
        self.assertEqual(self.manager.active(), [two])
        self.assertEqual(self.manager.expire(), [])
        self.now += 120
        self.assertEqual(self.manager.expire(), [two])

    def test_cancel_group_and_individual(self):
        one = self.manager.start(1)
        group = self.manager.start(1, group=True)
        self.assertTrue(self.manager.remove(one.id))
        self.assertFalse(self.manager.remove(one.id))
        self.assertTrue(self.manager.remove(group.id))
        self.now += 600
        self.assertEqual(self.manager.expire(), [])

    def test_duration_validation(self):
        for invalid in (0, -1, 1000, True, 2.5, "5", None):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.manager.start(invalid)
        self.assertEqual(self.manager.start(999).remaining(self.now), 59940)

    def test_format(self):
        self.assertEqual(format_time(0), "00:00")
        self.assertEqual(format_time(65), "01:05")
        self.assertEqual(format_time(6000), "100:00")
        self.assertEqual(format_time(-5), "00:00")
