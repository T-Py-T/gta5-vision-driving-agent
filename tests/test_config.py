"""Headless checks for configurable dataset paths and the cleaned pipeline scripts.

Intents: issue #62 (dataset and model locations come from ``GTA5_*`` settings,
defaults keep the old relative paths, bad values fail loudly, every batch is
written under the data directory, and the train and drive scripts read one
model name) and issues #3, #8, #9 and #10 (the collect, train, balance and
weighting scripts import without Windows-only modules, without running, and
keep their behaviour).
"""

from __future__ import annotations

import importlib
import random
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from src.config import (
    PipelineConfig,
    batch_file_path,
    load_config,
    next_batch_index,
    require_model_name,
)
from src.policy import keys_to_output

# Imported by name so the type check of this file runs without numpy installed,
# as the scripts themselves are.
np: Any = importlib.import_module("numpy")

SCRIPT_MODULES = (
    "src.collect_data",
    "src.train_model",
    "src.training.balance_data",
    "src.training.create_training_data",
    "src.weighting_class_distributor",
)


def _script(name: str) -> Any:
    return importlib.import_module(name)


def test_defaults_keep_the_historical_relative_paths() -> None:
    assert load_config({}) == PipelineConfig(
        data_dir=Path("data"),
        balanced_file=Path("training_data.npy"),
        file_i_end=1860,
        model_name="",
        prev_model="",
        load_model=False,
    )


def test_blank_settings_count_as_unset() -> None:
    config = load_config(
        {"GTA5_DATA_DIR": "  ", "GTA5_BALANCED_FILE": "", "GTA5_FILE_I_END": " "}
    )

    assert config.data_dir == Path("data")
    assert config.balanced_file == Path("training_data.npy")
    assert config.file_i_end == 1860


def test_posix_paths_and_model_settings_are_read() -> None:
    config = load_config(
        {
            "GTA5_DATA_DIR": "/mnt/gta5/phase7",
            "GTA5_BALANCED_FILE": "/mnt/gta5/balanced/three-class.npy",
            "GTA5_FILE_I_END": "42",
            "GTA5_MODEL_NAME": "  pygta5-inception-v3  ",
            "GTA5_PREV_MODEL": " pygta5-inception-v2 ",
            "GTA5_LOAD_MODEL": "yes",
        }
    )

    assert config.data_dir == Path("/mnt/gta5/phase7")
    assert config.balanced_file == Path("/mnt/gta5/balanced/three-class.npy")
    assert config.file_i_end == 42
    assert config.model_name == "pygta5-inception-v3"
    assert config.prev_model == "pygta5-inception-v2"
    assert config.load_model is True


def test_windows_data_dir_is_kept_verbatim_and_holds_the_balanced_file() -> None:
    config = load_config({"GTA5_DATA_DIR": r"J:\phase10-random-padded"})

    assert str(config.data_dir) == str(Path(r"J:\phase10-random-padded"))
    assert config.balanced_file == Path(r"J:\phase10-random-padded") / (
        "training_data.npy"
    )
    assert batch_file_path(7, config.data_dir) == Path(r"J:\phase10-random-padded") / (
        "training_data-7.npy"
    )


def test_windows_balanced_file_overrides_the_data_dir_default() -> None:
    config = load_config(
        {
            "GTA5_DATA_DIR": r"X:\pygta5\phase7-larger-color",
            "GTA5_BALANCED_FILE": r"X:\pygta5\balanced.npy",
        }
    )

    assert config.balanced_file == Path(r"X:\pygta5\balanced.npy")


def test_home_shorthand_is_expanded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))

    config = load_config(
        {"GTA5_DATA_DIR": "~/gta5", "GTA5_BALANCED_FILE": "~/gta5/balanced.npy"}
    )

    assert config.data_dir == tmp_path / "gta5"
    assert config.balanced_file == tmp_path / "gta5" / "balanced.npy"


def test_process_environment_is_read_when_no_mapping_is_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GTA5_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GTA5_FILE_I_END", "12")

    config = load_config()

    assert config.data_dir == tmp_path
    assert config.file_i_end == 12
    assert batch_file_path(3) == tmp_path / "training_data-3.npy"


@pytest.mark.parametrize("raw", ["abc", "1.5", "0", "-3"])
def test_invalid_file_i_end_names_the_setting(raw: str) -> None:
    with pytest.raises(ValueError, match="GTA5_FILE_I_END"):
        load_config({"GTA5_FILE_I_END": raw})


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1", True),
        ("true", True),
        ("YES", True),
        (" on ", True),
        ("0", False),
        ("false", False),
        ("No", False),
        ("off", False),
        ("", False),
    ],
)
def test_load_model_accepts_common_boolean_words(raw: str, expected: bool) -> None:
    assert load_config({"GTA5_LOAD_MODEL": raw}).load_model is expected


def test_invalid_load_model_names_the_setting() -> None:
    with pytest.raises(ValueError, match="GTA5_LOAD_MODEL"):
        load_config({"GTA5_LOAD_MODEL": "maybe"})


def test_batch_file_path_uses_the_numbered_batch_name(tmp_path: Path) -> None:
    assert batch_file_path(1, tmp_path) == tmp_path / "training_data-1.npy"
    assert batch_file_path(5, env={"GTA5_DATA_DIR": "/mnt/gta5/phase7"}) == Path(
        "/mnt/gta5/phase7/training_data-5.npy"
    )


def test_batch_file_path_rejects_indices_below_one(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="at least 1"):
        batch_file_path(0, tmp_path)


def test_next_batch_index_continues_after_existing_batches(tmp_path: Path) -> None:
    assert next_batch_index(tmp_path / "not-created-yet") == 1
    assert next_batch_index(tmp_path) == 1

    (tmp_path / "training_data-1.npy").touch()
    (tmp_path / "training_data-2.npy").touch()
    assert next_batch_index(tmp_path) == 3


def test_next_batch_index_fills_the_first_gap(tmp_path: Path) -> None:
    (tmp_path / "training_data-1.npy").touch()
    (tmp_path / "training_data-3.npy").touch()

    assert next_batch_index(tmp_path) == 2


def test_require_model_name_strips_a_given_name() -> None:
    assert require_model_name("  pygta5-inception-v3 ") == "pygta5-inception-v3"


@pytest.mark.parametrize("name", ["", "   "])
def test_require_model_name_rejects_blank_names(name: str) -> None:
    with pytest.raises(ValueError, match="GTA5_MODEL_NAME"):
        require_model_name(name)
    with pytest.raises(ValueError, match="GTA5_PREV_MODEL"):
        require_model_name(name, setting_name="GTA5_PREV_MODEL")


@pytest.mark.parametrize("module_name", SCRIPT_MODULES)
def test_scripts_import_headlessly_without_running(module_name: str) -> None:
    module = _script(module_name)

    assert callable(module.main)


def test_train_model_stops_before_building_when_model_name_is_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GTA5_MODEL_NAME", raising=False)

    with pytest.raises(ValueError, match="GTA5_MODEL_NAME"):
        _script("src.train_model").main()


def test_train_model_requires_prev_model_when_loading(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GTA5_MODEL_NAME", "pygta5-inception-v3")
    monkeypatch.setenv("GTA5_LOAD_MODEL", "1")
    monkeypatch.delenv("GTA5_PREV_MODEL", raising=False)

    with pytest.raises(ValueError, match="GTA5_PREV_MODEL"):
        _script("src.train_model").main()


class _ModelLoaded(Exception):
    """Stops the drive loop once it has loaded a model, before its countdown."""


def test_drive_loop_stops_before_windows_capture_when_model_name_is_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    drive = _script("src.test_model")
    monkeypatch.delenv("GTA5_MODEL_NAME", raising=False)

    def load_windows_runtime() -> None:
        raise AssertionError("Windows capture loaded before the model name check")

    monkeypatch.setattr(drive, "_load_runtime", load_windows_runtime)

    with pytest.raises(ValueError, match="GTA5_MODEL_NAME"):
        drive.main()


def test_drive_loop_loads_the_model_named_by_the_setting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    drive = _script("src.test_model")
    monkeypatch.setenv("GTA5_MODEL_NAME", "  pygta5-inception-v3 ")
    loaded: list[str] = []

    class Model:
        def load(self, name: str) -> None:
            loaded.append(name)
            raise _ModelLoaded

    def load_runtime_with_model() -> None:
        monkeypatch.setattr(drive, "googlenet", lambda *_, **__: Model(), raising=False)

    monkeypatch.setattr(drive, "_load_runtime", load_runtime_with_model)

    with pytest.raises(_ModelLoaded):
        drive.main()
    assert loaded == ["pygta5-inception-v3"]


def _frames(count: int) -> list[Any]:
    return [np.full((27, 48, 3), index % 256, dtype=np.uint8) for index in range(count)]


def test_full_batches_are_saved_under_the_data_dir(tmp_path: Path) -> None:
    collect_data = _script("src.collect_data")
    label = keys_to_output(["W", "A"])
    samples = [[frame, label] for frame in _frames(500)]

    remaining, next_index = collect_data.save_batch_if_full(samples, 3, tmp_path)

    assert remaining == []
    assert next_index == 4
    saved = np.load(tmp_path / "training_data-3.npy", allow_pickle=True)
    assert saved.shape == (500, 2)
    assert saved[0][1] == label
    assert np.array_equal(saved[499][0], samples[499][0])


def test_partial_batches_are_kept_in_memory(tmp_path: Path) -> None:
    collect_data = _script("src.collect_data")
    samples = [[frame, keys_to_output(["W"])] for frame in _frames(499)]

    remaining, next_index = collect_data.save_batch_if_full(samples, 1, tmp_path)

    assert remaining is samples
    assert next_index == 1
    assert list(tmp_path.iterdir()) == []


def test_balance_keeps_an_equal_share_of_each_turn_class() -> None:
    balance = _script("src.training.balance_data").balance_three_class_samples
    frames = _frames(11)
    labels = [[1, 0, 0]] * 5 + [[0, 1, 0]] * 3 + [[0, 0, 1]] * 2 + [[0, 0, 0]]
    samples = [[frame, label] for frame, label in zip(frames, labels)]

    balanced = balance(samples, rng=random.Random(7))

    assert Counter(tuple(label) for _, label in balanced) == {
        (1, 0, 0): 2,
        (0, 1, 0): 2,
        (0, 0, 1): 2,
    }
    input_frames = {id(frame) for frame in frames}
    assert all(id(frame) in input_frames for frame, _ in balanced)


def test_balance_returns_nothing_when_a_class_is_missing() -> None:
    balance = _script("src.training.balance_data").balance_three_class_samples
    samples = [[frame, [1, 0, 0]] for frame in _frames(3)]

    assert balance(samples, rng=random.Random(7)) == []


def test_keras_model_path_can_be_overridden() -> None:
    weighting = _script("src.weighting_class_distributor")

    assert weighting.model_path({}) == (
        "trained_models/1536269759_xception-v1_p-01.0456_ta-0.73_va-0.38.model"
    )
    assert (
        weighting.model_path({"GTA5_KERAS_MODEL_PATH": "trained_models/v2.model"})
        == "trained_models/v2.model"
    )
