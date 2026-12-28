"""Headless checks for the Windows keyboard and mouse helpers.

Intent: GitHub issue #4 (directkeys imports and builds key events off Windows,
keeps the PressKey/ReleaseKey names) and issue #5 (keys parses its documented key
strings, including hex codes and pauses, and sends the expected input structs).
SendInput is replaced by a recorder, so nothing reaches the operating system.
"""

import ctypes
from typing import Any

import pytest

from src import directkeys
from src import keys as keys_module
from src.keys import INPUT, Keys

# DirectInput scan codes for the driving keys, from the scan code table that
# directkeys.py cites.
SCAN_W = 0x11
SCAN_A = 0x1E
SCAN_S = 0x1F
SCAN_D = 0x20

# Windows virtual-key codes for W and A (the ASCII capitals).
VK_W = 0x57
VK_A = 0x41

# KEYEVENTF_SCANCODE and KEYEVENTF_KEYUP from the Win32 KEYBDINPUT documentation.
SCANCODE = 0x0008
KEYUP = 0x0002

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1


def record_directkeys_events(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    events: list[Any] = []

    def fake_send_input(event: Any) -> int:
        events.append(event)
        return 1

    monkeypatch.setattr(directkeys, "_send_input", fake_send_input)
    return events


def keyboard_fields(event: Any) -> tuple[int, int, int, int]:
    return (event.type, event.ii.ki.wVk, event.ii.ki.wScan, event.ii.ki.dwFlags)


def test_driving_keys_use_directinput_scan_codes() -> None:
    assert (directkeys.W, directkeys.A, directkeys.S, directkeys.D) == (
        SCAN_W,
        SCAN_A,
        SCAN_S,
        SCAN_D,
    )


def test_press_key_sends_scan_code_press(monkeypatch: pytest.MonkeyPatch) -> None:
    events = record_directkeys_events(monkeypatch)

    directkeys.press_key(SCAN_W)

    assert [keyboard_fields(e) for e in events] == [
        (INPUT_KEYBOARD, 0, SCAN_W, SCANCODE)
    ]


def test_release_key_sends_scan_code_key_up(monkeypatch: pytest.MonkeyPatch) -> None:
    events = record_directkeys_events(monkeypatch)

    directkeys.release_key(SCAN_A)

    assert [keyboard_fields(e) for e in events] == [
        (INPUT_KEYBOARD, 0, SCAN_A, SCANCODE | KEYUP)
    ]


def test_legacy_names_press_and_release(monkeypatch: pytest.MonkeyPatch) -> None:
    events = record_directkeys_events(monkeypatch)

    directkeys.PressKey(SCAN_S)
    directkeys.ReleaseKey(SCAN_D)

    assert [keyboard_fields(e) for e in events] == [
        (INPUT_KEYBOARD, 0, SCAN_S, SCANCODE),
        (INPUT_KEYBOARD, 0, SCAN_D, SCANCODE | KEYUP),
    ]


def test_directkeys_send_without_windll_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delattr(ctypes, "windll", raising=False)

    with pytest.raises(RuntimeError, match="Windows"):
        directkeys.press_key(SCAN_W)


def record_keys_inputs(
    monkeypatch: pytest.MonkeyPatch, keys: Keys
) -> tuple[list[INPUT], list[float]]:
    inputs: list[INPUT] = []
    sleeps: list[float] = []

    def fake_send_input(*sent: INPUT) -> int:
        inputs.extend(sent)
        return len(sent)

    monkeypatch.setattr(keys.keys_worker, "send_input", fake_send_input)
    monkeypatch.setattr(keys_module, "sleep", sleeps.append)
    return inputs, sleeps


def keys_keyboard_fields(event: INPUT) -> tuple[int, int, int, int]:
    ki = event.union.ki
    return (event.type, ki.wVk, ki.wScan, ki.dwFlags)


def run_key_string(keys: Keys, string: str) -> list[str] | bool:
    result = keys.parseKeyString(string)
    assert keys.keys_process is not None
    keys.keys_process.join(timeout=5)
    assert not keys.keys_process.is_alive()
    return result


def test_parse_direct_keys_with_pause_and_hex_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    keys = Keys()
    inputs, sleeps = record_keys_inputs(monkeypatch, keys)

    # The example from the keys.py __main__ block: -4 is a 4 ms pause and 0x01
    # is the hex code of Esc.
    assert run_key_string(keys, "a_down,-4,a_up,0x01") is True

    assert [keys_keyboard_fields(e) for e in inputs] == [
        (INPUT_KEYBOARD, SCAN_A, SCAN_A, SCANCODE),
        (INPUT_KEYBOARD, SCAN_A, SCAN_A, SCANCODE | KEYUP),
        (INPUT_KEYBOARD, 0x01, 0x01, SCANCODE),
        (INPUT_KEYBOARD, 0x01, 0x01, SCANCODE | KEYUP),
    ]
    assert sleeps == [0, 0.004, 0, 0]


def test_parse_virtual_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    keys = Keys()
    inputs, _ = record_keys_inputs(monkeypatch, keys)

    assert run_key_string(keys, "vk,w_down,w_up") is True

    assert [keys_keyboard_fields(e) for e in inputs] == [
        (INPUT_KEYBOARD, VK_W, VK_W, 0),
        (INPUT_KEYBOARD, VK_W, VK_W, KEYUP),
    ]


def test_parse_invalid_tokens_returns_errors_without_worker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    keys = Keys()
    inputs, _ = record_keys_inputs(monkeypatch, keys)

    result = keys.parseKeyString("0xzz,-abc,0x100,-20000,nope,a")

    assert result == ["0XZZ", "-ABC", "0X100", "-20000", "NOPE"]
    assert keys.keys_process is None
    assert keys.keys_worker.key_queue.empty()
    assert inputs == []


def test_each_keys_instance_has_its_own_queue() -> None:
    first, second = Keys(), Keys()

    first.keys_worker.key_queue.put(None)

    assert first.keys_worker.key_queue.qsize() == 1
    assert second.keys_worker.key_queue.empty()


def test_direct_key_sends_direct_and_virtual_keys(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    keys = Keys()
    inputs, _ = record_keys_inputs(monkeypatch, keys)

    keys.directKey("w")
    keys.directKey("a", keys.key_release, key_type=keys.virtual_keys)
    keys.directKey("0x01")

    assert [keys_keyboard_fields(e) for e in inputs] == [
        (INPUT_KEYBOARD, SCAN_W, SCAN_W, SCANCODE),
        (INPUT_KEYBOARD, VK_A, VK_A, KEYUP),
        (INPUT_KEYBOARD, 0x01, 0x01, SCANCODE),
    ]


def test_direct_mouse_sends_move_and_button_flags(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    keys = Keys()
    inputs, _ = record_keys_inputs(monkeypatch, keys)

    keys.directMouse(5, -3)
    keys.directMouse(buttons=keys.mouse_lb_press)

    # MOUSEEVENTF_MOVE is 0x0001 and MOUSEEVENTF_LEFTDOWN is 0x0002.
    assert [
        (e.type, e.union.mi.dx, e.union.mi.dy, e.union.mi.dwFlags) for e in inputs
    ] == [
        (INPUT_MOUSE, 5, -3, 0x0001),
        (INPUT_MOUSE, 0, 0, 0x0002),
    ]


def test_keys_send_without_windll_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delattr(ctypes, "windll", raising=False)
    keys = Keys()

    with pytest.raises(RuntimeError, match="Windows"):
        keys.directKey("w")
