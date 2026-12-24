"""Record 160x120 grayscale frames with three-class (A, W, D) key labels.

Runs on Windows with the game in an 800x600 window at the top-left corner of
the screen. Press T to pause or resume. Samples are appended to
``GTA5_BALANCED_FILE`` (see ``src/config.py``), which is saved every 1000
samples. Run from the repository root with
``python -m src.training.create_training_data``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

try:
    from src.collect_data import countdown, save_samples, toggle_pause, windows_input
    from src.config import load_config
except ModuleNotFoundError as exc:
    # Run with only the src folder importable, as the other capture scripts are.
    if exc.name != "src":
        raise
    from collect_data import countdown, save_samples, toggle_pause, windows_input
    from config import load_config

CAPTURE_REGION = (0, 40, 800, 640)
FRAME_SIZE = (160, 120)
SAVE_EVERY = 1000


def keys_to_output(keys: list[str]) -> list[int]:
    """Convert keys to a one-hot ``[A, W, D]`` list; anything but A or D is W."""

    output = [0, 0, 0]
    if "A" in keys:
        output[0] = 1
    elif "D" in keys:
        output[2] = 1
    else:
        output[1] = 1
    return output


def load_existing(file_name: Path) -> list[list[Any]]:
    if file_name.is_file():
        print("File exists, loading previous data!")
        # Samples are [frame, label] object pairs, which need pickling to load.
        return [list(sample) for sample in np.load(file_name, allow_pickle=True)]
    print("File does not exist, starting fresh!")
    return []


def main() -> None:
    import cv2

    grab_screen, key_check = windows_input()
    file_name = load_config().balanced_file
    file_name.parent.mkdir(parents=True, exist_ok=True)
    training_data = load_existing(file_name)

    countdown()
    paused = False
    while True:
        if not paused:
            screen = grab_screen(region=CAPTURE_REGION)
            screen = cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)
            screen = cv2.resize(screen, FRAME_SIZE)
            training_data.append([screen, keys_to_output(key_check())])

            if len(training_data) % SAVE_EVERY == 0:
                print(len(training_data))
                save_samples(file_name, training_data)

        paused = toggle_pause(paused, key_check())


if __name__ == "__main__":
    main()
