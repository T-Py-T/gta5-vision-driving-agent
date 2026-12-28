# Code by Daniel Kukiela (https://twitter.com/daniel_kukiela)

from __future__ import annotations

import ctypes
from queue import Queue
from threading import Thread
from time import sleep
from typing import Any, ClassVar

# One parsed entry of a key string: a key press/release or a pause.
QueuedKey = dict[str, Any]


def _user32() -> Any:
    # SendInput is looked up per call, not at import, so this module imports on
    # Linux and macOS, where ctypes has no windll.
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        raise RuntimeError("keys can only send input events on Windows")
    return windll.user32


# main keys class
class Keys:
    # key constants
    direct_keys = 0x0008
    virtual_keys = 0x0000
    key_press = 0x0000
    key_release = 0x0002

    # mouse constants
    mouse_move = 0x0001
    mouse_lb_press = 0x0002
    mouse_lb_release = 0x0004
    mouse_rb_press = 0x0008
    mouse_rb_release = 0x0010
    mouse_mb_press = 0x0020
    mouse_mb_release = 0x0040

    # direct keys
    dk: ClassVar[dict[str, int]] = {
        "1":            0x02,
        "2":            0x03,
        "3":            0x04,
        "4":            0x05,
        "5":            0x06,
        "6":            0x07,
        "7":            0x08,
        "8":            0x09,
        "9":            0x0A,
        "0":            0x0B,

        "NUMPAD1":      0x4F,       "NP1":      0x4F,
        "NUMPAD2":      0x50,       "NP2":      0x50,
        "NUMPAD3":      0x51,       "NP3":      0x51,
        "NUMPAD4":      0x4B,       "NP4":      0x4B,
        "NUMPAD5":      0x4C,       "NP5":      0x4C,
        "NUMPAD6":      0x4D,       "NP6":      0x4D,
        "NUMPAD7":      0x47,       "NP7":      0x47,
        "NUMPAD8":      0x48,       "NP8":      0x48,
        "NUMPAD9":      0x49,       "NP9":      0x49,
        "NUMPAD0":      0x52,       "NP0":      0x52,
        "DIVIDE":       0xB5,       "NPDV":     0xB5,
        "MULTIPLY":     0x37,       "NPM":      0x37,
        "SUBSTRACT":    0x4A,       "NPS":      0x4A,
        "ADD":          0x4E,       "NPA":      0x4E,
        "DECIMAL":      0x53,       "NPDC":     0x53,
        "NUMPADENTER":  0x9C,       "NPE":      0x9C,

        "A":            0x1E,
        "B":            0x30,
        "C":            0x2E,
        "D":            0x20,
        "E":            0x12,
        "F":            0x21,
        "G":            0x22,
        "H":            0x23,
        "I":            0x17,
        "J":            0x24,
        "K":            0x25,
        "L":            0x26,
        "M":            0x32,
        "N":            0x31,
        "O":            0x18,
        "P":            0x19,
        "Q":            0x10,
        "R":            0x13,
        "S":            0x1F,
        "T":            0x14,
        "U":            0x16,
        "V":            0x2F,
        "W":            0x11,
        "X":            0x2D,
        "Y":            0x15,
        "Z":            0x2C,

        "F1":           0x3B,
        "F2":           0x3C,
        "F3":           0x3D,
        "F4":           0x3E,
        "F5":           0x3F,
        "F6":           0x40,
        "F7":           0x41,
        "F8":           0x42,
        "F9":           0x43,
        "F10":          0x44,
        "F11":          0x57,
        "F12":          0x58,

        "UP":           0xC8,
        "LEFT":         0xCB,
        "RIGHT":        0xCD,
        "DOWN":         0xD0,

        "ESC":          0x01,
        "SPACE":        0x39,       "SPC":      0x39,
        "RETURN":       0x1C,       "ENT":      0x1C,
        "INSERT":       0xD2,       "INS":      0xD2,
        "DELETE":       0xD3,       "DEL":      0xD3,
        "HOME":         0xC7,
        "END":          0xCF,
        "PRIOR":        0xC9,       "PGUP":     0xC9,
        "NEXT":         0xD1,       "PGDN":     0xD1,
        "BACK":         0x0E,
        "TAB":          0x0F,
        "LCONTROL":     0x1D,       "LCTRL":    0x1D,
        "RCONTROL":     0x9D,       "RCTRL":    0x9D,
        "LSHIFT":       0x2A,       "LSH":      0x2A,
        "RSHIFT":       0x36,       "RSH":      0x36,
        "LMENU":        0x38,       "LALT":     0x38,
        "RMENU":        0xB8,       "RALT":     0xB8,
        "LWIN":         0xDB,
        "RWIN":         0xDC,
        "APPS":         0xDD,
        "CAPITAL":      0x3A,       "CAPS":     0x3A,
        "NUMLOCK":      0x45,       "NUM":      0x45,
        "SCROLL":       0x46,       "SCR":      0x46,

        "MINUS":        0x0C,       "MIN":      0x0C,
        "LBRACKET":     0x1A,       "LBR":      0x1A,
        "RBRACKET":     0x1B,       "RBR":      0x1B,
        "SEMICOLON":    0x27,       "SEM":      0x27,
        "APOSTROPHE":   0x28,       "APO":      0x28,
        "GRAVE":        0x29,       "GRA":      0x29,
        "BACKSLASH":    0x2B,       "BSL":      0x2B,
        "COMMA":        0x33,       "COM":      0x33,
        "PERIOD":       0x34,       "PER":      0x34,
        "SLASH":        0x35,       "SLA":      0x35,
    }

    # virtual keys
    vk: ClassVar[dict[str, int]] = {
        "1":            0x31,
        "2":            0x32,
        "3":            0x33,
        "4":            0x34,
        "5":            0x35,
        "6":            0x36,
        "7":            0x37,
        "8":            0x38,
        "9":            0x39,
        "0":            0x30,

        "NUMPAD1":      0x61,       "NP1":      0x61,
        "NUMPAD2":      0x62,       "NP2":      0x62,
        "NUMPAD3":      0x63,       "NP3":      0x63,
        "NUMPAD4":      0x64,       "NP4":      0x64,
        "NUMPAD5":      0x65,       "NP5":      0x65,
        "NUMPAD6":      0x66,       "NP6":      0x66,
        "NUMPAD7":      0x67,       "NP7":      0x67,
        "NUMPAD8":      0x68,       "NP8":      0x68,
        "NUMPAD9":      0x69,       "NP9":      0x69,
        "NUMPAD0":      0x60,       "NP0":      0x60,
        "DIVIDE":       0x6F,       "NPDV":     0x6F,
        "MULTIPLY":     0x6A,       "NPM":      0x6A,
        "SUBSTRACT":    0x6D,       "NPS":      0x6D,
        "ADD":          0x6B,       "NPA":      0x6B,
        "DECIMAL":      0x6E,       "NPDC":     0x6E,
        "NUMPADENTER":  0x0D,       "NPE":      0x0D,

        "A":            0x41,
        "B":            0x42,
        "C":            0x43,
        "D":            0x44,
        "E":            0x45,
        "F":            0x46,
        "G":            0x47,
        "H":            0x48,
        "I":            0x49,
        "J":            0x4A,
        "K":            0x4B,
        "L":            0x4C,
        "M":            0x4D,
        "N":            0x4E,
        "O":            0x4F,
        "P":            0x50,
        "Q":            0x51,
        "R":            0x52,
        "S":            0x53,
        "T":            0x54,
        "U":            0x55,
        "V":            0x56,
        "W":            0x57,
        "X":            0x58,
        "Y":            0x59,
        "Z":            0x5A,

        "F1":           0x70,
        "F2":           0x71,
        "F3":           0x72,
        "F4":           0x73,
        "F5":           0x74,
        "F6":           0x75,
        "F7":           0x76,
        "F8":           0x77,
        "F9":           0x78,
        "F10":          0x79,
        "F11":          0x7A,
        "F12":          0x7B,

        "UP":           0x26,
        "LEFT":         0x25,
        "RIGHT":        0x27,
        "DOWN":         0x28,

        "ESC":          0x1B,
        "SPACE":        0x20,       "SPC":      0x20,
        "RETURN":       0x0D,       "ENT":      0x0D,
        "INSERT":       0x2D,       "INS":      0x2D,
        "DELETE":       0x2E,       "DEL":      0x2E,
        "HOME":         0x24,
        "END":          0x23,
        "PRIOR":        0x21,       "PGUP":     0x21,
        "NEXT":         0x22,       "PGDN":     0x22,
        "BACK":         0x08,
        "TAB":          0x09,
        "LCONTROL":     0xA2,       "LCTRL":    0xA2,
        "RCONTROL":     0xA3,       "RCTRL":    0xA3,
        "LSHIFT":       0xA0,       "LSH":      0xA0,
        "RSHIFT":       0xA1,       "RSH":      0xA1,
        "LMENU":        0xA4,       "LALT":     0xA4,
        "RMENU":        0xA5,       "RALT":     0xA5,
        "LWIN":         0x5B,
        "RWIN":         0x5C,
        "APPS":         0x5D,
        "CAPITAL":      0x14,       "CAPS":     0x14,
        "NUMLOCK":      0x90,       "NUM":      0x90,
        "SCROLL":       0x91,       "SCR":      0x91,

        "MINUS":        0xBD,       "MIN":      0xBD,
        "LBRACKET":     0xDB,       "LBR":      0xDB,
        "RBRACKET":     0xDD,       "RBR":      0xDD,
        "SEMICOLON":    0xBA,       "SEM":      0xBA,
        "APOSTROPHE":   0xDE,       "APO":      0xDE,
        "GRAVE":        0xC0,       "GRA":      0xC0,
        "BACKSLASH":    0xDC,       "BSL":      0xDC,
        "COMMA":        0xBC,       "COM":      0xBC,
        "PERIOD":       0xBE,       "PER":      0xBE,
        "SLASH":        0xBF,       "SLA":      0xBF,
    }

    # setup object
    def __init__(self, common: Any = None) -> None:
        self.keys_worker = KeysWorker(self)
        self.keys_process: Thread | None = None
        self.common = common
        self.standalone = common is None

    # parses keys string and adds keys to the queue; returns the invalid tokens,
    # or True once the keys are queued
    def parseKeyString(self, string: str) -> list[str] | bool:
        if not self.standalone:
            self.common.info(f"Processing keys: {string}")

        key_queue: list[QueuedKey] = []
        errors: list[str] = []

        # defaults to direct keys
        key_type = self.direct_keys

        for token in string.upper().split(","):
            try:
                key_type, item = self._parse_key_token(token, key_type)
            except ValueError:
                errors.append(token)
                continue
            if item is not None:
                key_queue.append(item)

        # if there are errors, do not process keys
        if errors:
            return errors

        self._enqueue_parsed_keys(key_queue)
        return True

    # returns the key type in force after the token and the queue entry it adds,
    # if any; raises ValueError for a token that is not a valid key or pause
    def _parse_key_token(
        self, token: str, key_type: int
    ) -> tuple[int, QueuedKey | None]:
        # up, down or stroke?
        subkey, *direction = token.split("_")
        up = not direction or direction[0] == "UP"
        down = not direction or direction[0] != "UP"

        # switch between virtual and direct keys
        if subkey == "VK":
            return self.virtual_keys, None
        if subkey == "DK":
            return self.direct_keys, None

        # key code; the string was upper-cased, so "0x01" arrives as "0X01"
        if subkey.startswith("0X"):
            code = self._parse_hex_code(subkey)
        elif subkey.startswith("-"):
            return key_type, self._parse_pause(subkey)
        else:
            code = self._lookup_key_name(subkey, key_type)
        return key_type, self._key_item(code, subkey, up, down, key_type)

    @staticmethod
    def _parse_hex_code(subkey: str) -> int:
        code = int(subkey, 16)
        if not 0 < code < 256:
            raise ValueError(f"key code out of range: {subkey}")
        return code

    # pause token, in milliseconds
    @staticmethod
    def _parse_pause(subkey: str) -> QueuedKey:
        pause_seconds = float(subkey.replace("-", "")) / 1000
        if not 0 < pause_seconds <= 10:
            raise ValueError(f"pause out of range: {subkey}")
        return {
            "key": None,
            "okey": "",
            "time": pause_seconds,
            "up": False,
            "down": False,
            "type": None,
        }

    # direct or virtual key name
    def _lookup_key_name(self, subkey: str, key_type: int) -> int:
        lookup_table = self.dk if key_type == self.direct_keys else self.vk
        if subkey not in lookup_table:
            raise ValueError(f"unknown key: {subkey}")
        return lookup_table[subkey]

    @staticmethod
    def _key_item(
        code: int, name: str, up: bool, down: bool, key_type: int
    ) -> QueuedKey:
        return {
            "key": code,
            "okey": name,
            "time": 0,
            "up": up,
            "down": down,
            "type": key_type,
        }

    def _enqueue_parsed_keys(self, key_queue: list[QueuedKey]) -> None:
        # create new thread if there is no active one
        if self.keys_process is None or not self.keys_process.is_alive():
            self.keys_process = Thread(target=self.keys_worker.process_queue)
            self.keys_process.start()

        # add keys to queue; None marks the end of this batch
        for item in key_queue:
            self.keys_worker.key_queue.put(item)
        self.keys_worker.key_queue.put(None)

    # direct key press
    def directKey(
        self, key: str, direction: int | None = None, key_type: int | None = None
    ) -> None:
        if key_type is None:
            key_type = self.direct_keys
        if direction is None:
            direction = self.key_press
        if key.lower().startswith("0x"):
            code = int(key, 16)
        else:
            lookup_table = self.dk if key_type == self.direct_keys else self.vk
            code = lookup_table.get(key.upper(), 0)

        self.keys_worker.send_key(code, direction | key_type)

    # direct mouse move or button press
    def directMouse(self, dx: int = 0, dy: int = 0, buttons: int = 0) -> None:
        self.keys_worker.send_mouse(dx, dy, buttons)


# threaded sending keys class
class KeysWorker:
    def __init__(self, keys: Keys) -> None:
        self.keys = keys
        self.key_queue: Queue[QueuedKey | None] = Queue()

    # main function, process key's queue in loop
    def process_queue(self) -> None:
        while True:
            item = self.key_queue.get()

            # end of a batch: stop once nothing else is queued
            if item is None:
                self.key_queue.task_done()
                if self.key_queue.empty():
                    return
                continue

            if not self.keys.standalone:
                self._log_queued_item(item)
            self._dispatch_queued_item(item)

            # mark as done (decrement internal queue counter)
            self.key_queue.task_done()

    def _dispatch_queued_item(self, item: QueuedKey) -> None:
        # not an actual key, just pause
        if not item["key"]:
            sleep(item["time"])
            return

        if item["down"]:
            self.send_key(item["key"], self.keys.key_press | item["type"])
        sleep(item["time"])
        if item["up"]:
            self.send_key(item["key"], self.keys.key_release | item["type"])

    def _log_queued_item(self, item: QueuedKey) -> None:
        highlight = "\033[1;35m"
        plain = "\033[0;37m"
        name = item["okey"] or "None"
        self.keys.common.info(
            f"Key: {highlight}{name}/{item['key']}{plain}, "
            f"duration: {highlight}{item['time']:f}{plain}, "
            f"direction: {highlight}{self._format_direction(item)}{plain}, "
            f"type: {highlight}{self._format_key_type(item)}",
            f"\033[0;35mKEY:    {plain}",
        )

    @staticmethod
    def _format_direction(item: QueuedKey) -> str:
        if item["up"] and item["down"]:
            return "BOTH"
        if item["up"]:
            return "UP"
        if item["down"]:
            return "DOWN"
        return "NONE"

    def _format_key_type(self, item: QueuedKey) -> str:
        if item["type"] is None:
            return "None"
        if item["type"] == self.keys.direct_keys:
            return "DK"
        return "VK"

    # send key
    def send_key(self, key: int, flags: int) -> None:
        self.send_input(self.keyboard(key, flags))

    # send mouse
    def send_mouse(self, dx: int, dy: int, buttons: int) -> None:
        if dx != 0 or dy != 0:
            buttons |= self.keys.mouse_move
        self.send_input(self.mouse(buttons, dx, dy))

    # send input
    def send_input(self, *inputs: INPUT) -> int:
        n_inputs = len(inputs)
        input_array = (INPUT * n_inputs)(*inputs)
        cb_size = ctypes.c_int(ctypes.sizeof(INPUT))
        result: int = _user32().SendInput(n_inputs, input_array, cb_size)
        return result

    # get input object
    def build_input(self, structure: ctypes.Structure) -> INPUT:
        if isinstance(structure, MOUSEINPUT):
            return INPUT(0, _INPUTunion(mi=structure))
        if isinstance(structure, KEYBDINPUT):
            return INPUT(1, _INPUTunion(ki=structure))
        if isinstance(structure, HARDWAREINPUT):
            return INPUT(2, _INPUTunion(hi=structure))
        raise TypeError("Cannot create INPUT structure!")

    # mouse input
    def mouse_input(self, flags: int, x: int, y: int, data: int) -> MOUSEINPUT:
        return MOUSEINPUT(x, y, data, flags, 0, None)

    # keyboard input
    def keybd_input(self, code: int, flags: int) -> KEYBDINPUT:
        return KEYBDINPUT(code, code, flags, 0, None)

    # hardware input
    def hardware_input(self, message: int, parameter: int) -> HARDWAREINPUT:
        return HARDWAREINPUT(
            message & 0xFFFFFFFF, parameter & 0xFFFF, parameter >> 16 & 0xFFFF
        )

    # mouse object
    def mouse(self, flags: int, x: int = 0, y: int = 0, data: int = 0) -> INPUT:
        return self.build_input(self.mouse_input(flags, x, y, data))

    # keyboard object
    def keyboard(self, code: int, flags: int = 0) -> INPUT:
        return self.build_input(self.keybd_input(code, flags))

    # hardware object
    def hardware(self, message: int, parameter: int = 0) -> INPUT:
        return self.build_input(self.hardware_input(message, parameter))


# types
LONG = ctypes.c_long
DWORD = ctypes.c_ulong
ULONG_PTR = ctypes.POINTER(DWORD)
WORD = ctypes.c_ushort


class MOUSEINPUT(ctypes.Structure):
    _fields_ = (
        ("dx", LONG),
        ("dy", LONG),
        ("mouseData", DWORD),
        ("dwFlags", DWORD),
        ("time", DWORD),
        ("dwExtraInfo", ULONG_PTR),
    )


class KEYBDINPUT(ctypes.Structure):
    _fields_ = (
        ("wVk", WORD),
        ("wScan", WORD),
        ("dwFlags", DWORD),
        ("time", DWORD),
        ("dwExtraInfo", ULONG_PTR),
    )


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = (("uMsg", DWORD), ("wParamL", WORD), ("wParamH", WORD))


class _INPUTunion(ctypes.Union):
    _fields_ = (("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT))


class INPUT(ctypes.Structure):
    _fields_ = (("type", DWORD), ("union", _INPUTunion))


# example:
if __name__ == "__main__":
    sleep(3)
    keys = Keys()

    # mouse movement
    for i in range(100):
        keys.directMouse(-1 * i, 0)
        sleep(0.004)

    # mouse keys
    keys.directMouse(buttons=keys.mouse_rb_press)
    sleep(0.5)
    keys.directMouse(buttons=keys.mouse_lb_press)
    sleep(2)
    keys.directMouse(buttons=keys.mouse_lb_release)
    sleep(0.5)
    keys.directMouse(buttons=keys.mouse_rb_release)

    # or
    keys.directMouse(buttons=keys.mouse_lb_press | keys.mouse_rb_press)
    sleep(2)
    keys.directMouse(buttons=keys.mouse_lb_release | keys.mouse_rb_release)

    # keyboard (direct keys)
    keys.directKey("a")
    sleep(0.04)
    keys.directKey("a", keys.key_release)

    # keyboard (virtual keys)
    keys.directKey("a", key_type=keys.virtual_keys)
    sleep(0.04)
    keys.directKey("a", keys.key_release, keys.virtual_keys)

    # queue of keys (direct keys, threaded, only for keyboard input)
    # -4 - pause for 4 ms, 0x01 - hex code of Esc
    keys.parseKeyString("a_down,-4,a_up,0x01")

    # queue of keys (virtual keys, threaded, only for keyboard input)
    keys.parseKeyString("vk,a_down,-4,a_up")  # -4 - pause for 4 ms
