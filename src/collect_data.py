"""Record game frames with the driving keys held at the time as numbered batches.

Runs on Windows with the game in a 1920x1080 window at the top-left corner of
the screen. Press T to pause or resume. Batches are written to ``GTA5_DATA_DIR``
(default ``data``) as ``training_data-<n>.npy``, continuing after the highest
existing batch number.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import numpy as np

try:
    from src.config import batch_file_path, load_config, next_batch_index
    from src.policy import keys_to_output
except ModuleNotFoundError as exc:
    # Run as ``python src/collect_data.py``: only the src folder is importable.
    if exc.name != "src":
        raise
    from config import batch_file_path, load_config, next_batch_index
    from policy import keys_to_output

CAPTURE_REGION = (0, 40, 1920, 1120)
FRAME_SIZE = (480, 270)
BATCH_SIZE = 500
PROGRESS_EVERY = 100
PAUSE_KEY = "T"

GrabScreen = Callable[..., Any]
KeyCheck = Callable[[], list[str]]


def windows_input() -> tuple[GrabScreen, KeyCheck]:
    """Import the Win32 screen and keyboard readers.

    They are imported here rather than at module level because ``win32gui``
    exists only on Windows, and the module must stay importable elsewhere.
    """

    try:
        from src.getkeys import key_check
        from src.grabscreen import grab_screen
    except ModuleNotFoundError as exc:
        if exc.name != "src":
            raise
        from getkeys import key_check
        from grabscreen import grab_screen
    return grab_screen, key_check


def countdown(seconds: int = 4) -> None:
    for remaining in range(seconds, 0, -1):
        print(remaining)
        time.sleep(1)


def toggle_pause(paused: bool, keys: Sequence[str]) -> bool:
    """Return the new pause state after reading ``keys`` for the pause key."""

    if PAUSE_KEY not in keys:
        return paused
    print("unpaused!" if paused else "Pausing!")
    # Give the key time to be released so one press toggles only once.
    time.sleep(1)
    return not paused


def capture_sample(grab_screen: GrabScreen, key_check: KeyCheck) -> list[Any]:
    import cv2

    screen = grab_screen(region=CAPTURE_REGION)
    screen = cv2.resize(screen, FRAME_SIZE)
    screen = cv2.cvtColor(screen, cv2.COLOR_BGR2RGB)
    return [screen, keys_to_output(key_check())]


def save_samples(file_name: Path, samples: list[list[Any]]) -> None:
    """Save ``[frame, label]`` pairs as an object array, as their shapes differ."""

    np.save(file_name, np.array(samples, dtype=object))


def save_batch_if_full(
    training_data: list[list[Any]], starting_value: int, data_dir: Path
) -> tuple[list[list[Any]], int]:
    """Save a full batch and return the emptied buffer with the next batch number."""

    count = len(training_data)
    if count % PROGRESS_EVERY == 0:
        print(count)
    if count < BATCH_SIZE:
        return training_data, starting_value
    file_name = batch_file_path(starting_value, data_dir)
    save_samples(file_name, training_data)
    print("SAVED", file_name)
    return [], starting_value + 1


def main() -> None:
    grab_screen, key_check = windows_input()
    data_dir = load_config().data_dir
    data_dir.mkdir(parents=True, exist_ok=True)
    starting_value = next_batch_index(data_dir)
    print("Next batch:", batch_file_path(starting_value, data_dir))

    countdown()
    training_data: list[list[Any]] = []
    paused = False
    print("STARTING!!!")
    while True:
        if not paused:
            training_data.append(capture_sample(grab_screen, key_check))
            training_data, starting_value = save_batch_if_full(
                training_data, starting_value, data_dir
            )
        paused = toggle_pause(paused, key_check())


if __name__ == "__main__":
    main()
