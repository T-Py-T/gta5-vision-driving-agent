"""Balance the three-class (left, forward, right) training file in place.

Reads and rewrites ``GTA5_BALANCED_FILE`` (default ``training_data.npy``, or
``training_data.npy`` inside ``GTA5_DATA_DIR`` when that is set). Run from the
repository root with ``python -m src.training.balance_data``.
"""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Iterable, Sequence
from typing import Any

try:
    from src.config import load_config
except ModuleNotFoundError as exc:
    # Run with only the src folder importable, as the other capture scripts are.
    if exc.name != "src":
        raise
    from config import load_config

LEFT = [1, 0, 0]
FORWARD = [0, 1, 0]
RIGHT = [0, 0, 1]


def balance_three_class_samples(
    samples: Iterable[Sequence[Any]], *, rng: random.Random | None = None
) -> list[list[Any]]:
    """Return an equal number of left, forward and right ``[frame, label]`` pairs.

    Each class is cut to the size of the smallest one; samples with any other
    label are dropped. The kept samples are chosen and ordered at random.
    """

    generator = rng if rng is not None else random.Random()
    shuffled = [list(sample) for sample in samples]
    generator.shuffle(shuffled)

    by_label: dict[str, list[list[Any]]] = {"left": [], "forward": [], "right": []}
    for img, choice in shuffled:
        label = list(choice)
        if label == LEFT:
            by_label["left"].append([img, choice])
        elif label == FORWARD:
            by_label["forward"].append([img, choice])
        elif label == RIGHT:
            by_label["right"].append([img, choice])

    keep = min(len(group) for group in by_label.values())
    final_data = (
        by_label["forward"][:keep] + by_label["left"][:keep] + by_label["right"][:keep]
    )
    generator.shuffle(final_data)
    return final_data


def main() -> None:
    import numpy as np
    import pandas as pd

    file_name = load_config().balanced_file
    # Samples are [frame, label] object pairs, which need pickling to load.
    train_data = np.load(file_name, allow_pickle=True)

    df = pd.DataFrame(list(train_data))
    print(df.head())
    print(Counter(df[1].apply(str)))

    final_data = balance_three_class_samples(train_data)
    print("Kept", len(final_data), "of", len(train_data), "samples")
    np.save(file_name, np.array(final_data, dtype=object))


if __name__ == "__main__":
    main()
