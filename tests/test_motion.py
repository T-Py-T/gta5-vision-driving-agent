"""Headless regression tests for motion detection and stuck-car recovery (issue #61).

Frames match the drive loop's resized capture: 270 x 480 RGB, uint8. A seeded
textured road-like frame stands in for a game capture so the tests need no
Windows screen grab, TensorFlow or win32 modules.
"""

import subprocess
import sys
from collections import deque
from pathlib import Path

import numpy as np
import numpy.typing as npt

from src.motion import delta_images, motion_detection
from src.test_model import (
    record_motion,
    select_weighted_action,
    trim_motion_log_after_recovery,
)

Frame = npt.NDArray[np.uint8]

FRAME_SHAPE = (270, 480, 3)

ROOT = Path(__file__).resolve().parents[1]


def _road_frame() -> Frame:
    """A sky-over-road frame with per-pixel texture, kept clear of 0 and 255."""
    rng = np.random.default_rng(20161012)
    frame = np.empty(FRAME_SHAPE, dtype=np.int16)
    frame[:110] = (150, 180, 210)  # sky
    frame[110:] = (90, 90, 95)  # asphalt
    frame += rng.integers(-20, 21, size=FRAME_SHAPE, dtype=np.int16)
    return frame.astype(np.uint8)


def _with_changed_block(frame: Frame, height: int, width: int, shift: int) -> Frame:
    changed = frame.astype(np.int16)
    changed[150 : 150 + height, 200 : 200 + width] += shift
    return changed.astype(np.uint8)


def test_delta_images_is_exact_per_channel_absolute_difference() -> None:
    t0 = np.array([[[10, 200, 0], [255, 30, 40]]], dtype=np.uint8)
    t2 = np.array([[[50, 100, 0], [0, 30, 41]]], dtype=np.uint8)

    delta = delta_images(t0, t2)

    expected = np.array([[[40, 100, 0], [255, 0, 1]]], dtype=np.uint8)
    np.testing.assert_array_equal(delta, expected)


def test_identical_frames_report_no_motion() -> None:
    frame = _road_frame()

    assert motion_detection(frame, frame.copy(), frame.copy()) == 0


def test_differences_at_or_below_threshold_report_no_motion() -> None:
    frame = _road_frame()
    rng = np.random.default_rng(7)
    noise = rng.integers(0, 17, size=FRAME_SHAPE, dtype=np.int16)
    noisy = (frame.astype(np.int16) + noise).astype(np.uint8)
    shifted = (frame.astype(np.int16) + 16).astype(np.uint8)

    assert motion_detection(frame, frame, noisy) == 0
    assert motion_detection(frame, frame, shifted) == 0


def test_changed_block_counts_each_changed_pixel() -> None:
    frame = _road_frame()
    moved = _with_changed_block(frame, height=40, width=50, shift=40)

    count = motion_detection(frame, frame, moved)

    assert count == 40 * 50
    assert count > 800


def test_larger_changed_region_counts_more_motion() -> None:
    frame = _road_frame()
    small = _with_changed_block(frame, height=40, width=50, shift=40)
    large = _with_changed_block(frame, height=80, width=100, shift=40)

    small_count = motion_detection(frame, frame, small)
    large_count = motion_detection(frame, frame, large)

    assert 0 < small_count < large_count


def test_window_with_fewer_than_25_samples_never_triggers_recovery() -> None:
    motion_log: deque[float] = deque(maxlen=25)

    for _ in range(24):
        motion_avg, stuck = record_motion(motion_log, 0)
        assert not stuck

    assert motion_avg == 0


def test_full_window_of_low_motion_triggers_recovery() -> None:
    motion_log: deque[float] = deque(maxlen=25)
    for _ in range(24):
        record_motion(motion_log, 120)

    motion_avg, stuck = record_motion(motion_log, 120)

    assert motion_avg == 120
    assert stuck


def test_full_window_at_or_above_required_motion_does_not_trigger_recovery() -> None:
    at_threshold: deque[float] = deque(maxlen=25)
    for _ in range(25):
        threshold_avg, threshold_stuck = record_motion(at_threshold, 800)
    driving: deque[float] = deque(maxlen=25)
    for count in (2000, 1500) * 13:
        driving_avg, driving_stuck = record_motion(driving, count)

    assert threshold_avg == 800
    assert not threshold_stuck
    # The deque keeps the newest 25: 13 x 1500 and 12 x 2000.
    assert driving_avg == 1740
    assert not driving_stuck


def test_trim_after_recovery_keeps_two_samples_and_does_not_retrigger() -> None:
    motion_log: deque[float] = deque(maxlen=25)
    for count in range(25):
        record_motion(motion_log, count)

    trim_motion_log_after_recovery(motion_log)

    assert list(motion_log) == [23, 24]
    motion_avg, stuck = record_motion(motion_log, 0)
    assert motion_avg == 15.667
    assert not stuck


def test_weighted_action_bias_overrides_raw_prediction() -> None:
    # Raw argmax is reverse (1); 0.1 x 4.5 = 0.45 beats 0.5 x 0.1 = 0.05.
    assert select_weighted_action([0.1, 0.5, 0, 0, 0, 0, 0, 0, 0]) == 0
    # Raw argmax is forward-right (5); 0.2 x 4.5 = 0.9 beats 0.3 x 1.8 = 0.54.
    assert select_weighted_action([0.2, 0, 0, 0, 0, 0.3, 0, 0, 0]) == 0
    # 0.1 x 4.5 = 0.45 loses to 0.3 x 1.8 = 0.54.
    assert select_weighted_action([0.1, 0, 0, 0, 0, 0.3, 0, 0, 0]) == 5
    # 0.3 x 0.5 = 0.15 for reverse-right beats 0.5 x 0.2 = 0.1 for no-key.
    assert select_weighted_action([0, 0, 0, 0, 0, 0, 0, 0.3, 0.5]) == 7


def test_importing_drive_loop_loads_no_windows_or_model_modules() -> None:
    # Importing src.test_model used to build and load the TFLearn model and pull
    # in win32 screen capture and key input at import time. A fresh interpreter
    # keeps other test files' imports of these helpers out of the check.
    names = ("grabscreen", "directkeys", "getkeys", "models")
    watched = sorted({*names, *(f"src.{name}" for name in names)})
    probe = (
        "import sys, src.test_model; "
        f"print(sorted(set({watched!r}) & set(sys.modules)))"
    )

    result = subprocess.run(
        [sys.executable, "-c", probe],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip() == "[]"
