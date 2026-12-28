# direct inputs
# source to this solution and code:
# http://stackoverflow.com/questions/14489013/simulate-python-keypresses-for-controlling-a-game
# http://www.gamespp.com/directx/directInputKeyboardScanCodes.html

import ctypes
import time

W = 0x11
A = 0x1E
S = 0x1F
D = 0x20

NP_2 = 0x50
NP_4 = 0x4B
NP_6 = 0x4D
NP_8 = 0x48

INPUT_KEYBOARD = 1
KEYEVENTF_SCANCODE = 0x0008
KEYEVENTF_KEYUP = 0x0002

# C struct redefinitions
PUL = ctypes.POINTER(ctypes.c_ulong)


class KeyBdInput(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", PUL),
    ]


class HardwareInput(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_ulong),
        ("wParamL", ctypes.c_short),
        ("wParamH", ctypes.c_ushort),
    ]


class MouseInput(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", PUL),
    ]


class InputI(ctypes.Union):
    _fields_ = [("ki", KeyBdInput), ("mi", MouseInput), ("hi", HardwareInput)]


class Input(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("ii", InputI)]


# Actual functions


def _send_input(event: Input) -> int:
    # SendInput is looked up per call, not at import, so this module imports and
    # builds Input structs on Linux and macOS, where ctypes has no windll.
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        raise RuntimeError("directkeys can only send key events on Windows")
    result: int = windll.user32.SendInput(1, ctypes.pointer(event), ctypes.sizeof(event))
    return result


def _keyboard_event(hex_key_code: int, flags: int) -> Input:
    extra = ctypes.c_ulong(0)
    ii_ = InputI()
    ii_.ki = KeyBdInput(0, hex_key_code, flags, 0, ctypes.pointer(extra))
    return Input(ctypes.c_ulong(INPUT_KEYBOARD), ii_)


def press_key(hex_key_code: int) -> None:
    _send_input(_keyboard_event(hex_key_code, KEYEVENTF_SCANCODE))


def release_key(hex_key_code: int) -> None:
    _send_input(_keyboard_event(hex_key_code, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP))


# Callers import the original names: from directkeys import PressKey, ReleaseKey
PressKey = press_key
ReleaseKey = release_key


if __name__ == "__main__":
    press_key(0x11)
    time.sleep(1)
    release_key(0x11)
    time.sleep(1)
