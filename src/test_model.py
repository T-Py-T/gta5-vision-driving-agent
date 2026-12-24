import importlib
import random
import time
from collections import deque
from collections.abc import MutableSequence, Sequence
from statistics import mean
from types import ModuleType

import cv2
import numpy as np

try:
    from src.config import load_config, require_model_name
    from src.motion import motion_detection
except ModuleNotFoundError as error:
    # Running as `python src/test_model.py` puts src/ itself on sys.path.
    if error.name != "src":
        raise
    from config import load_config, require_model_name
    from motion import motion_detection

GAME_WIDTH = 1920
GAME_HEIGHT = 1080

LOG_LEN = 25
MOTION_REQ = 800

WIDTH = 480
HEIGHT = 270
LR = 1e-3

# Per-class bias applied to the model's nine-class prediction, in
# src.policy.ACTION_LABELS order; it favours forward driving over reversing.
ACTION_WEIGHTS = (4.5, 0.1, 0.1, 0.1, 1.8, 1.8, 0.5, 0.5, 0.2)


def _import_runtime_module(name: str) -> ModuleType:
    """Import a Windows or TFLearn helper from the src package or the script folder.

    grabscreen, directkeys, getkeys and models touch win32, ctypes.windll or
    tflearn at import time, so they load only when the drive loop starts and
    importing this module headlessly stays side-effect free.
    """
    try:
        return importlib.import_module(f"src.{name}")
    except ModuleNotFoundError as error:
        if error.name != "src":
            raise
        return importlib.import_module(name)


def _load_runtime() -> None:
    global PressKey, ReleaseKey, W, A, S, D, grab_screen, key_check, googlenet
    directkeys = _import_runtime_module("directkeys")
    PressKey = directkeys.PressKey
    ReleaseKey = directkeys.ReleaseKey
    W, A, S, D = directkeys.W, directkeys.A, directkeys.S, directkeys.D
    grab_screen = _import_runtime_module("grabscreen").grab_screen
    key_check = _import_runtime_module("getkeys").key_check
    googlenet = _import_runtime_module("models").inception_v3


def select_weighted_action(
    prediction: Sequence[float], weights: Sequence[float] = ACTION_WEIGHTS
) -> int:
    return int(
        np.argmax(
            np.asarray(prediction, dtype=float) * np.asarray(weights, dtype=float)
        )
    )


def record_motion(
    motion_log: MutableSequence[float],
    delta_count: float,
    *,
    motion_req: float = MOTION_REQ,
    log_len: int = LOG_LEN,
) -> tuple[float, bool]:
    """Log one frame's motion and report the window average and whether we are stuck.

    Recovery only triggers once the window holds log_len samples, so a fresh
    start or a just-trimmed log cannot fire on a single still frame.
    """
    motion_log.append(delta_count)
    motion_avg = round(mean(motion_log), 3)
    return motion_avg, motion_avg < motion_req and len(motion_log) >= log_len


def trim_motion_log_after_recovery(
    motion_log: MutableSequence[float], *, log_len: int = LOG_LEN
) -> None:
    """Drop the oldest samples after an evasive maneuver, keeping the newest two."""
    for _ in range(min(len(motion_log), max(0, log_len - 2))):
        del motion_log[0]


def straight():
    PressKey(W)
    ReleaseKey(A)
    ReleaseKey(D)
    ReleaseKey(S)


def left():
    if random.randrange(0, 3) == 1:
        PressKey(W)
    else:
        ReleaseKey(W)
    PressKey(A)
    ReleaseKey(S)
    ReleaseKey(D)


def right():
    if random.randrange(0, 3) == 1:
        PressKey(W)
    else:
        ReleaseKey(W)
    PressKey(D)
    ReleaseKey(A)
    ReleaseKey(S)


def reverse():
    PressKey(S)
    ReleaseKey(A)
    ReleaseKey(W)
    ReleaseKey(D)


def forward_left():
    PressKey(W)
    PressKey(A)
    ReleaseKey(D)
    ReleaseKey(S)


def forward_right():
    PressKey(W)
    PressKey(D)
    ReleaseKey(A)
    ReleaseKey(S)


def reverse_left():
    PressKey(S)
    PressKey(A)
    ReleaseKey(W)
    ReleaseKey(D)


def reverse_right():
    PressKey(S)
    PressKey(D)
    ReleaseKey(W)
    ReleaseKey(A)


def no_keys():
    if random.randrange(0, 3) == 1:
        PressKey(W)
    else:
        ReleaseKey(W)
    ReleaseKey(A)
    ReleaseKey(S)
    ReleaseKey(D)


def main():
    # Checked before the Windows capture and key modules load, so a missing
    # setting fails on any platform instead of after the screen grab starts.
    model_name = require_model_name(
        load_config().model_name, setting_name="GTA5_MODEL_NAME"
    )
    _load_runtime()

    model = googlenet(WIDTH, HEIGHT, 3, LR, output=9)
    model.load(model_name)
    print("We have loaded a previous model!!!!")

    motion_log = deque(maxlen=LOG_LEN)

    for i in list(range(4))[::-1]:
        print(i + 1)
        time.sleep(1)

    paused = False

    screen = grab_screen(region=(0, 40, GAME_WIDTH, GAME_HEIGHT + 40))
    screen = cv2.cvtColor(screen, cv2.COLOR_BGR2RGB)
    prev = cv2.resize(screen, (WIDTH, HEIGHT))

    t_minus = prev
    t_now = prev
    t_plus = prev

    while True:
        if not paused:
            screen = grab_screen(region=(0, 40, GAME_WIDTH, GAME_HEIGHT + 40))
            screen = cv2.cvtColor(screen, cv2.COLOR_BGR2RGB)

            last_time = time.time()
            screen = cv2.resize(screen, (WIDTH, HEIGHT))

            delta_count = motion_detection(t_minus, t_now, t_plus)

            t_minus = t_now
            t_now = t_plus
            t_plus = screen
            t_plus = cv2.blur(t_plus, (4, 4))

            prediction = model.predict([screen.reshape(WIDTH, HEIGHT, 3)])[0]
            mode_choice = select_weighted_action(prediction)

            if mode_choice == 0:
                straight()
                choice_picked = "straight"
            elif mode_choice == 1:
                reverse()
                choice_picked = "reverse"
            elif mode_choice == 2:
                left()
                choice_picked = "left"
            elif mode_choice == 3:
                right()
                choice_picked = "right"
            elif mode_choice == 4:
                forward_left()
                choice_picked = "forward+left"
            elif mode_choice == 5:
                forward_right()
                choice_picked = "forward+right"
            elif mode_choice == 6:
                reverse_left()
                choice_picked = "reverse+left"
            elif mode_choice == 7:
                reverse_right()
                choice_picked = "reverse+right"
            elif mode_choice == 8:
                no_keys()
                choice_picked = "nokeys"

            motion_avg, stuck = record_motion(motion_log, delta_count)
            print(
                f"loop took {round(time.time() - last_time, 3)} seconds. "
                f"Motion: {motion_avg}. Choice: {choice_picked}"
            )

            if stuck:
                print("WERE PROBABLY STUCK FFS, initiating some evasive maneuvers.")

                # 0 = reverse straight, turn left out
                # 1 = reverse straight, turn right out
                # 2 = reverse left, turn right out
                # 3 = reverse right, turn left out

                quick_choice = random.randrange(0, 4)

                if quick_choice == 0:
                    reverse()
                    time.sleep(random.uniform(1, 2))
                    forward_left()
                    time.sleep(random.uniform(1, 2))

                elif quick_choice == 1:
                    reverse()
                    time.sleep(random.uniform(1, 2))
                    forward_right()
                    time.sleep(random.uniform(1, 2))

                elif quick_choice == 2:
                    reverse_left()
                    time.sleep(random.uniform(1, 2))
                    forward_right()
                    time.sleep(random.uniform(1, 2))

                elif quick_choice == 3:
                    reverse_right()
                    time.sleep(random.uniform(1, 2))
                    forward_left()
                    time.sleep(random.uniform(1, 2))

                trim_motion_log_after_recovery(motion_log)

        keys = key_check()

        # p pauses game and can get annoying.
        if "T" in keys:
            if paused:
                paused = False
                time.sleep(1)
            else:
                paused = True
                ReleaseKey(A)
                ReleaseKey(W)
                ReleaseKey(D)
                ReleaseKey(S)
                time.sleep(1)


if __name__ == "__main__":
    main()
