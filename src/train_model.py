"""Train the Inception-v3 driving model on the numbered batches in GTA5_DATA_DIR.

Set ``GTA5_MODEL_NAME`` to the name the model is saved under. To continue from
an earlier model, also set ``GTA5_LOAD_MODEL=1`` and ``GTA5_PREV_MODEL``.
``GTA5_FILE_I_END`` is the highest batch number to read; missing batch numbers
are skipped.
"""

from __future__ import annotations

from random import shuffle
from typing import Any

import numpy as np

try:
    from src.config import (
        PipelineConfig,
        batch_file_path,
        load_config,
        require_model_name,
    )
except ModuleNotFoundError as exc:
    # Run as ``python src/train_model.py``: only the src folder is importable.
    if exc.name != "src":
        raise
    from config import (
        PipelineConfig,
        batch_file_path,
        load_config,
        require_model_name,
    )

WIDTH = 480
HEIGHT = 270
LR = 1e-3
EPOCHS = 30
VALIDATION_SAMPLES = 50
SAVE_EVERY = 10


def build_model(model_name: str, prev_model: str) -> Any:
    """Build the network, loading ``prev_model`` when given.

    tflearn is imported here, not at module level, so the module imports
    without it.
    """

    try:
        from src.models import inception_v3 as googlenet
    except ModuleNotFoundError as exc:
        if exc.name != "src":
            raise
        from models import inception_v3 as googlenet

    model = googlenet(WIDTH, HEIGHT, 3, LR, output=9, model_name=model_name)
    if prev_model:
        model.load(prev_model)
        print("Loaded previous model", prev_model)
    return model


def fit_batch(model: Any, train_data: Any, model_name: str) -> None:
    """Fit one batch, holding out its last samples so validation data is unseen."""

    train = train_data[:-VALIDATION_SAMPLES]
    test = train_data[-VALIDATION_SAMPLES:]

    x = np.array([sample[0] for sample in train]).reshape(-1, WIDTH, HEIGHT, 3)
    y = [sample[1] for sample in train]
    test_x = np.array([sample[0] for sample in test]).reshape(-1, WIDTH, HEIGHT, 3)
    test_y = [sample[1] for sample in test]

    model.fit(
        {"input": x},
        {"targets": y},
        n_epoch=1,
        validation_set=({"input": test_x}, {"targets": test_y}),
        snapshot_step=2500,
        show_metric=True,
        run_id=model_name,
    )


def train_epoch(model: Any, config: PipelineConfig, model_name: str) -> None:
    data_order = list(range(1, config.file_i_end + 1))
    shuffle(data_order)
    for count, index in enumerate(data_order):
        file_name = batch_file_path(index, config.data_dir)
        try:
            # Batches hold [frame, label] object pairs, which need pickling to load.
            train_data = np.load(file_name, allow_pickle=True)
        except FileNotFoundError:
            print("Skipping missing batch", file_name)
            continue
        print(file_name.name, len(train_data))
        fit_batch(model, train_data, model_name)

        if count % SAVE_EVERY == 0:
            print("SAVING MODEL!")
            model.save(model_name)


def main() -> None:
    config = load_config()
    model_name = require_model_name(config.model_name, setting_name="GTA5_MODEL_NAME")
    prev_model = ""
    if config.load_model:
        prev_model = require_model_name(
            config.prev_model, setting_name="GTA5_PREV_MODEL"
        )
    model = build_model(model_name, prev_model)
    for _ in range(EPOCHS):
        train_epoch(model, config, model_name)


if __name__ == "__main__":
    main()
