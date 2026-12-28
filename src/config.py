"""Environment-driven dataset and model paths for the collect, balance and train steps.

Every setting is optional: numbered batches default to the relative ``data``
folder and the balanced file to ``training_data.npy`` in the working directory,
so a fresh checkout runs without editing source. Invalid values fail loudly with
a ``ValueError`` that names the variable.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

DEFAULT_DATA_DIR = Path("data")
BALANCED_FILE_NAME = "training_data.npy"
DEFAULT_FILE_I_END = 1860

_TRUE_WORDS = frozenset({"1", "true", "yes", "on"})
_FALSE_WORDS = frozenset({"0", "false", "no", "off", ""})


@dataclass(frozen=True)
class PipelineConfig:
    data_dir: Path
    balanced_file: Path
    file_i_end: int
    model_name: str
    prev_model: str
    load_model: bool


def _text(env: Mapping[str, str], name: str) -> str:
    return env.get(name, "").strip()


def _parse_file_i_end(raw: str) -> int:
    if not raw:
        return DEFAULT_FILE_I_END
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(
            f"GTA5_FILE_I_END must be a whole number of at least 1, got {raw!r}"
        ) from None
    if value < 1:
        raise ValueError(f"GTA5_FILE_I_END must be at least 1, got {value}")
    return value


def _parse_bool(raw: str, name: str) -> bool:
    word = raw.lower()
    if word in _TRUE_WORDS:
        return True
    if word in _FALSE_WORDS:
        return False
    raise ValueError(
        f"{name} must be one of 1/true/yes/on or 0/false/no/off, got {raw!r}"
    )


def load_config(env: Mapping[str, str] | None = None) -> PipelineConfig:
    """Resolve the pipeline settings from ``env`` (``os.environ`` when omitted)."""

    source = os.environ if env is None else env
    data_dir_text = _text(source, "GTA5_DATA_DIR")
    data_dir = Path(data_dir_text).expanduser() if data_dir_text else DEFAULT_DATA_DIR

    balanced_text = _text(source, "GTA5_BALANCED_FILE")
    if balanced_text:
        balanced_file = Path(balanced_text).expanduser()
    elif data_dir_text:
        balanced_file = data_dir / BALANCED_FILE_NAME
    else:
        # Unconfigured runs keep writing beside the script, as they always did.
        balanced_file = Path(BALANCED_FILE_NAME)

    return PipelineConfig(
        data_dir=data_dir,
        balanced_file=balanced_file,
        file_i_end=_parse_file_i_end(_text(source, "GTA5_FILE_I_END")),
        model_name=_text(source, "GTA5_MODEL_NAME"),
        prev_model=_text(source, "GTA5_PREV_MODEL"),
        load_model=_parse_bool(_text(source, "GTA5_LOAD_MODEL"), "GTA5_LOAD_MODEL"),
    )


def batch_file_path(
    index: int,
    data_dir: Path | None = None,
    *,
    env: Mapping[str, str] | None = None,
) -> Path:
    """Return the path of numbered batch ``index`` (1-based) in the data directory."""

    if index < 1:
        raise ValueError(f"batch index must be at least 1, got {index}")
    root = data_dir if data_dir is not None else load_config(env).data_dir
    return root / f"training_data-{index}.npy"


def next_batch_index(data_dir: Path) -> int:
    """Return the first batch index with no file yet, so collection never overwrites."""

    index = 1
    while batch_file_path(index, data_dir).exists():
        index += 1
    return index


def require_model_name(name: str, *, setting_name: str = "GTA5_MODEL_NAME") -> str:
    """Return ``name`` stripped, or fail naming the setting that must be filled in."""

    stripped = name.strip()
    if not stripped:
        raise ValueError(f"{setting_name} must be set to a model name")
    return stripped
