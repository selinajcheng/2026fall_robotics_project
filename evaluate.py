"""Run battery-aware evaluation without rendering.

Preserves the original baseline evaluation CSV.
"""

import argparse
import csv
import os
from pathlib import Path
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from main import (
    Demo,
    STATION_CELL,
    robot_center_cell,
    CLOCK_SPEED
)


def run_trial(seed, limit, speed):
    demo = Demo(
        seed=seed,
        time_scale=speed
    )

    error = ""
    resumed = 0
    previous_cycles = 0

    try:
        for _ in range(round(limit * 60 / speed)):
            demo.update(1 / 60)

            # Verify that charging occurs only at the station.
            if (
                demo.battery.charging
                and robot_center_cell(demo.robot) != STATION_CELL
            ):
                raise AssertionError(
                    "Charging away from station"
                )

            if demo.battery.charge_cycles > previous_cycles:
                previous_cycles = demo.battery.charge_cycles

            # Verify that the robot resumes movement after charging.
            if (
                previous_cycles > resumed
                and not demo.battery.charging
                and demo.robot.path
            ):
                resumed = previous_cycles

            if demo.completion_logged or demo.battery_shutdown:
                break

    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"

    collected = demo.collector.collected_count
    total = demo.total_trash

    visited = len(demo.visited)
    reachable = len(demo.reachable)

    collection_rate = (
        round(100 * collected / total, 2)
        if total
        else 0
    )

    coverage = (
        round(100 * visited / reachable, 2)
        if reachable
        else 0
    )

    return {
        "Seed": seed,

        "Completed": demo.completion_logged,

        "Collected": collected,

        "Total_Trash": total,

        "Collection_Rate": collection_rate,

        "Unloads": demo.collector.unloads,

        "Visited_Cells": visited,

        "Total_Reachable": reachable,

        "Coverage": coverage,

        "Time_1x_sec": round(
            demo.equivalent_1x_seconds,
            2
        ),

        "Within_600_sec": (
            demo.completion_logged
            and demo.equivalent_1x_seconds <= 600.0001
        ),

        "Charge_Cycles": demo.battery.charge_cycles,

        "Resumed_Cycles": resumed,

        "Battery_Returns": demo.battery_return_count,

        "Minimum_Battery": round(
            demo.battery.minimum_level,
            3
        ),

        "Final_Battery": round(
            demo.battery.level,
            3
        ),

        "Charging_Time_1x_sec": round(
            demo.battery.charging_seconds / CLOCK_SPEED,
            2
        ),

        "Shutdown": demo.battery_shutdown,

        "Error": error
    }


def main():
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--seeds",
        nargs="+",
        type=int,
        default=list(range(1, 11))
    )

    parser.add_argument(
        "--limit",
        type=float,
        default=1200
    )

    parser.add_argument(
        "--speed",
        type=float,
        default=1
    )

    parser.add_argument(
        "--output",
        default="battery_evaluation.csv"
    )

    args = parser.parse_args()

    if args.limit <= 0 or not 0.5 <= args.speed <= 5:
        parser.error(
            "Limit must be positive and speed must be between 0.5 and 5"
        )

    output = Path(args.output).resolve()

    # Prevent accidental overwriting of previous evaluation evidence.
    if output.exists():
        parser.error(
            f"{output} already exists; choose a different --output"
        )

    original_directory = Path.cwd()

    pygame.init()
    pygame.display.set_mode((1, 1))

    try:
        # Keep the built-in simulation metrics separate from
        # the original project metrics and evaluation results.
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)

            try:
                with output.open("x", newline="") as csv_file:
                    writer = None

                    for index, seed in enumerate(args.seeds, start=1):
                        print(
                            f"\nRunning trial {index}/{len(args.seeds)} "
                            f"(Seed {seed})...",
                            flush=True
                        )

                        row = run_trial(
                            seed,
                            args.limit,
                            args.speed
                        )

                        if writer is None:
                            writer = csv.DictWriter(
                                csv_file,
                                fieldnames=list(row)
                            )

                            writer.writeheader()

                        writer.writerow(row)
                        csv_file.flush()

                        print(
                            f"Completed: {row['Completed']}"
                            f"\nTrash: {row['Collected']}/{row['Total_Trash']}"
                            f"\nCollection rate: {row['Collection_Rate']}%"
                            f"\nCoverage: {row['Coverage']}%"
                            f"\nTime: {row['Time_1x_sec']} seconds"
                            f"\nCharging cycles: {row['Charge_Cycles']}"
                            f"\nSuccessful resumptions: {row['Resumed_Cycles']}"
                            f"\nMinimum battery: {row['Minimum_Battery']}%"
                            f"\nFinal battery: {row['Final_Battery']}%"
                            f"\nShutdown: {row['Shutdown']}"
                            f"\nError: {row['Error'] or 'None'}",
                            flush=True
                        )

            finally:
                os.chdir(original_directory)

    finally:
        pygame.quit()

    print(f"\nResults saved to: {output}")


if __name__ == "__main__":
    main()
