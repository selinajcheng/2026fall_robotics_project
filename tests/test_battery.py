import unittest
from sim.battery import Battery


class TestBattery(unittest.TestCase):

    def test_full_runtime(self):
        battery = Battery()

        battery.drain(8 * 3600)

        self.assertTrue(battery.is_empty)
        self.assertEqual(battery.minimum_level, 0)

    def test_low_threshold(self):
        battery = Battery()

        battery.drain(8 * 3600 * 0.7)

        self.assertTrue(battery.is_low)
        self.assertTrue(battery.needs_charge())

    def test_distance_reserve(self):
        battery = Battery()
        battery.level = 50

        self.assertFalse(battery.needs_charge())

        self.assertTrue(
            battery.needs_charge(2 * 3600)
        )

    def test_charge_and_resume(self):
        battery = Battery()
        battery.level = 20
        battery.returning = True

        battery.start_charging()

        self.assertFalse(battery.returning)

        battery.drain(3600)
        self.assertEqual(battery.level, 20)

        self.assertFalse(battery.charge(3600))

        self.assertTrue(
            battery.charge(2 * 3600)
        )

        self.assertEqual(battery.level, 100)
        self.assertFalse(battery.charging)
        self.assertEqual(battery.charge_cycles, 1)

        self.assertAlmostEqual(
            battery.charging_seconds,
            8640
        )

        battery.drain(3600)
        self.assertLess(battery.level, 100)

    def test_full_battery_does_not_start_cycle(self):
        battery = Battery()

        battery.start_charging()

        self.assertFalse(battery.charging)
        self.assertFalse(battery.charge(3600))
        self.assertEqual(battery.charge_cycles, 0)

    def test_invalid_parameters(self):
        invalid_parameters = (
            {"runtime_hours": 0},
            {"charging_hours": -1},
            {"low_threshold": 100},
            {"runtime_hours": float("nan")},
            {"safety_reserve": -1},
            {"safety_reserve": 100},
        )

        for kwargs in invalid_parameters:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    Battery(**kwargs)

    def test_increased_safety_reserve(self):
        """Return earlier when travel and delays consume energy."""

        battery = Battery(
            low_threshold=30,
            safety_reserve=35
        )

        battery.level = 45

        self.assertFalse(battery.needs_charge())

        self.assertTrue(
            battery.needs_charge(3600)
        )

    def test_charge_multiple_cycles(self):
        """Verify repeated charging does not break battery operation."""

        battery = Battery()

        for cycle in range(1, 4):
            battery.drain(4 * 3600)

            self.assertAlmostEqual(
                battery.level,
                50.0
            )

            battery.start_charging()

            self.assertTrue(
                battery.charge(3 * 3600)
            )

            self.assertEqual(battery.level, 100)
            self.assertEqual(battery.charge_cycles, cycle)
            self.assertFalse(battery.charging)

    def test_battery_never_negative(self):
        battery = Battery()

        battery.drain(24 * 3600)

        self.assertEqual(battery.level, 0)
        self.assertTrue(battery.is_empty)

    def test_battery_never_exceeds_capacity(self):
        battery = Battery()

        battery.drain(3600)
        battery.start_charging()
        battery.charge(24 * 3600)

        self.assertEqual(battery.level, 100)
        self.assertTrue(battery.is_full)


if __name__ == "__main__":
    unittest.main()
