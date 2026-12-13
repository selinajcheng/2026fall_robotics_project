"""Constant-rate battery model for the autonomous sidewalk robot.

All durations passed to this class are simulated city seconds.
The 8-hour runtime and 3-hour charge are modeling assumptions.
"""

import math


class Battery:
    def __init__(
        self,
        runtime_hours=8.0,
        charging_hours=3.0,
        low_threshold=30.0,
        safety_reserve=35.0,
    ):
        if not all(
            math.isfinite(v) and v > 0
            for v in (runtime_hours, charging_hours)
        ):
            raise ValueError("Battery durations must be positive and finite")

        if not 0 < low_threshold < 100:
            raise ValueError("Invalid low battery threshold")

        if not 0 <= safety_reserve < 100:
            raise ValueError("Invalid battery safety reserve")

        self.level = 100.0
        self.runtime_hours = runtime_hours
        self.charging_hours = charging_hours
        self.low_threshold = low_threshold
        self.safety_reserve = safety_reserve

        self.charging = False
        self.returning = False
        self.charge_cycles = 0
        self.minimum_level = 100.0
        self.charging_seconds = 0.0

    @property
    def is_low(self):
        return self.level <= self.low_threshold

    @property
    def is_empty(self):
        return self.level <= 0.0

    @property
    def is_full(self):
        return self.level >= 100.0

    def drain(self, simulated_seconds):
        """Consume battery during normal operation, including waiting."""
        if not self.charging:
            consumption = (
                100.0 * max(0.0, simulated_seconds)
                / (self.runtime_hours * 3600)
            )

            self.level = max(0.0, self.level - consumption)

            self.minimum_level = min(
                self.minimum_level,
                self.level
            )

    def needs_charge(self, return_seconds=0.0):
        """Reserve travel energy and additional energy for delays."""

        return_energy = (
            100.0 * max(0.0, return_seconds)
            / (self.runtime_hours * 3600)
        )

        reserve = min(
            95.0,
            max(
                self.low_threshold,
                return_energy + self.safety_reserve
            )
        )

        return self.level <= reserve

    def start_charging(self):
        self.charging = not self.is_full
        self.returning = False

    def charge(self, simulated_seconds):
        """Recharge and report whether charging is complete."""

        if not self.charging:
            return False

        seconds = max(0.0, simulated_seconds)
        rate = 100.0 / (self.charging_hours * 3600)

        self.charging_seconds += min(
            seconds,
            (100.0 - self.level) / rate
        )

        self.level = min(
            100.0,
            self.level + rate * seconds
        )

        if self.level >= 100.0 - 1e-9:
            self.level = 100.0
            self.charging = False
            self.charge_cycles += 1
            return True

        return False
