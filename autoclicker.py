#!/usr/bin/env python3
"""Configurable autoclicker for repetitive farming tasks.

The script can run in a safe dry-run mode without GUI dependencies. Real mouse
control requires installing pyautogui and setting "dry_run": false in config.
"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol


@dataclass(frozen=True)
class ClickPoint:
    """A single click target."""

    x: int | None = None
    y: int | None = None
    button: str = "left"
    clicks: int = 1


@dataclass(frozen=True)
class AutoClickerConfig:
    """Runtime settings loaded from JSON."""

    interval_seconds: float = 1.0
    random_jitter_seconds: float = 0.0
    startup_delay_seconds: float = 3.0
    duration_seconds: float | None = None
    cycles: int | None = None
    dry_run: bool = True
    move_duration_seconds: float = 0.0
    points: tuple[ClickPoint, ...] = (ClickPoint(),)


class MouseController(Protocol):
    """Subset of mouse methods used by the clicker."""

    def click(self, x: int | None = None, y: int | None = None, clicks: int = 1, button: str = "left") -> None:
        ...

    def moveTo(self, x: int, y: int, duration: float = 0.0) -> None:  # noqa: N802 - pyautogui API name
        ...


class DryRunMouse:
    """Mouse implementation that logs intended actions instead of clicking."""

    def click(self, x: int | None = None, y: int | None = None, clicks: int = 1, button: str = "left") -> None:
        target = "current cursor" if x is None or y is None else f"({x}, {y})"
        print(f"dry-run: click {target}, button={button}, clicks={clicks}")

    def moveTo(self, x: int, y: int, duration: float = 0.0) -> None:  # noqa: N802 - pyautogui API name
        print(f"dry-run: move to ({x}, {y}) in {duration:.2f}s")


def _number(value: Any, name: str, minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    result = float(value)
    if minimum is not None and result < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return result


def _optional_int(value: Any, name: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer or null")
    if value <= 0:
        raise ValueError(f"{name} must be > 0")
    return value


def _point(raw: Any, index: int) -> ClickPoint:
    if not isinstance(raw, dict):
        raise ValueError(f"points[{index}] must be an object")

    x = raw.get("x")
    y = raw.get("y")
    if (x is None) != (y is None):
        raise ValueError(f"points[{index}] must define both x and y, or neither")
    if x is not None and (isinstance(x, bool) or not isinstance(x, int)):
        raise ValueError(f"points[{index}].x must be an integer")
    if y is not None and (isinstance(y, bool) or not isinstance(y, int)):
        raise ValueError(f"points[{index}].y must be an integer")

    button = raw.get("button", "left")
    if button not in {"left", "middle", "right"}:
        raise ValueError(f"points[{index}].button must be left, middle, or right")

    clicks = raw.get("clicks", 1)
    if isinstance(clicks, bool) or not isinstance(clicks, int) or clicks <= 0:
        raise ValueError(f"points[{index}].clicks must be a positive integer")

    return ClickPoint(x=x, y=y, button=button, clicks=clicks)


def load_config(path: str | Path) -> AutoClickerConfig:
    """Load and validate autoclicker settings from a JSON file."""

    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("config root must be an object")

    points_raw = raw.get("points", [{}])
    if not isinstance(points_raw, list) or not points_raw:
        raise ValueError("points must be a non-empty array")

    return AutoClickerConfig(
        interval_seconds=_number(raw.get("interval_seconds", 1.0), "interval_seconds", 0.0),
        random_jitter_seconds=_number(raw.get("random_jitter_seconds", 0.0), "random_jitter_seconds", 0.0),
        startup_delay_seconds=_number(raw.get("startup_delay_seconds", 3.0), "startup_delay_seconds", 0.0),
        duration_seconds=None
        if raw.get("duration_seconds") is None
        else _number(raw.get("duration_seconds"), "duration_seconds", 0.0),
        cycles=_optional_int(raw.get("cycles"), "cycles"),
        dry_run=bool(raw.get("dry_run", True)),
        move_duration_seconds=_number(raw.get("move_duration_seconds", 0.0), "move_duration_seconds", 0.0),
        points=tuple(_point(point, index) for index, point in enumerate(points_raw)),
    )


def compute_delay(interval_seconds: float, random_jitter_seconds: float) -> float:
    """Return an interval with optional symmetric jitter, never below zero."""

    if random_jitter_seconds <= 0:
        return interval_seconds
    return max(0.0, interval_seconds + random.uniform(-random_jitter_seconds, random_jitter_seconds))


def get_mouse_controller(dry_run: bool) -> MouseController:
    """Return a dry-run or pyautogui-backed mouse controller."""

    if dry_run:
        return DryRunMouse()
    if importlib.util.find_spec("pyautogui") is None:
        raise RuntimeError('pyautogui is required when "dry_run" is false. Install it with: python -m pip install pyautogui')
    return importlib.import_module("pyautogui")


def run_clicker(config: AutoClickerConfig, mouse: MouseController | None = None) -> int:
    """Run the click loop and return the number of clicks issued."""

    controller = mouse or get_mouse_controller(config.dry_run)
    deadline = None if config.duration_seconds is None else time.monotonic() + config.duration_seconds
    completed_cycles = 0
    total_clicks = 0

    if config.startup_delay_seconds:
        print(f"Starting in {config.startup_delay_seconds:.1f}s. Move the cursor to a screen corner to abort pyautogui.")
        time.sleep(config.startup_delay_seconds)

    while True:
        if config.cycles is not None and completed_cycles >= config.cycles:
            break
        if deadline is not None and time.monotonic() >= deadline:
            break

        for point in config.points:
            if point.x is not None and point.y is not None and config.move_duration_seconds:
                controller.moveTo(point.x, point.y, duration=config.move_duration_seconds)
            controller.click(x=point.x, y=point.y, clicks=point.clicks, button=point.button)
            total_clicks += point.clicks

        completed_cycles += 1
        if config.cycles is not None and completed_cycles >= config.cycles:
            break
        delay = compute_delay(config.interval_seconds, config.random_jitter_seconds)
        if delay:
            time.sleep(delay)

    print(f"Finished: {completed_cycles} cycle(s), {total_clicks} click(s).")
    return total_clicks


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Configurable autoclicker for repetitive farming tasks.")
    parser.add_argument("config", help="Path to a JSON configuration file")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_clicker(load_config(args.config))


if __name__ == "__main__":
    main()
