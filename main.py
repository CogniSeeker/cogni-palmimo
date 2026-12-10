"""Run a Palmimo wave and nod demo in dry-run or live mode."""

import argparse

from palmimo_sdk import DynamixelDriver, Palmimo
from palmimo_sdk.shutdown import StopRequest, interrupt_on_signals, park


def run_demo(robot: Palmimo, *, live: bool) -> None:
    for label, select_motion, seconds in (
        ("Wave", robot.wave, 4),
        ("Nod", robot.nod, 2),
        ("Stop", robot.stop, 2),
    ):
        select_motion()
        if live:
            print(f"{label}: {seconds} s", flush=True)
            robot.run(seconds=seconds)
            continue

        frames = robot.step_n(round(seconds * robot.fps))
        ticks = [tick for frame in frames for tick in frame.values()]
        print(
            f"{label}: {len(frames)} frames, {len(frames[0])} servos, "
            f"target range {min(ticks)}–{max(ticks)} ticks"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Move the physical Palmimo")
    args = parser.parse_args()

    if not args.live:
        print("Dry run: computing servo targets without a hardware driver.")
        run_demo(Palmimo(), live=False)
        return

    print("Live mode: connecting to the Palmimo servo bus.", flush=True)
    robot = Palmimo(driver=DynamixelDriver())
    completed = False
    with interrupt_on_signals(StopRequest()):
        try:
            robot.connect()
            run_demo(robot, live=True)
            completed = True
        except KeyboardInterrupt:
            print("Live demo interrupted. Releasing the robot.", flush=True)
        finally:
            # After an interrupted or failed run, skip extra leg motion.
            park(robot, legs=completed)


if __name__ == "__main__":
    main()
