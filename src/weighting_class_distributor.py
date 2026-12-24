'''
After noticing such a substantial improvment 2.6% after my own manual changes,
validating my expectations, i've decided to automate this process.

Each round scores the Keras model on the pickled validation chunks with the
current class weights, logs the result, then lowers the weight of the class the
model predicted most often. Set ``GTA5_KERAS_MODEL_PATH`` to score another model.
'''

from __future__ import annotations

import os
import pickle
from collections.abc import Iterator, Mapping
from typing import Any

import numpy as np

validation_dir = "prepared_validation_data"

DEFAULT_MODEL_PATH = (
    "trained_models/1536269759_xception-v1_p-01.0456_ta-0.73_va-0.38.model"
)

USE_WEIGHTS = True


DECAY = 0.9
#          w0     s1     a2    d3    wa4     wd5   sa6     sd7     nk8
WEIGHTS = [1.0,  1.0,   1.0,  1.0,   1.0,    1.0,  1.0,    1.0,    1.0]


mapping_dict = {0: "W",
                1: "S",
                2: "A",
                3: "D",
                4: "WA",
                5: "WD",
                6: "SA",
                7: "SD",
                8: "NK",}


close_dict = {
              0: {4: 0.3, 5: 0.3, 8: 0.05},  # Should be W, but said WA or WD NK nbd
              1: {6: 0.3, 7: 0.3, 8: 0.05},  # Should be S, but said SA OR SD, NK nbd
              2: {4: 0.3, 6: 0.3},           # Should be A, but SA or WA
              3: {5: 0.3, 7: 0.3},           # Shoudl be D, but SD or WD
              4: {2: 0.5},                   # Should be WA, but A
              5: {3: 0.5},                   # Should be WD, but D
              6: {1: 0.3, 2: 0.3},           # Should be SA, but S or A
              7: {1: 0.3, 3: 0.3},           # Should be SD, but S or D
              8: {0: 0.05, 1: 0.05, 2: 0.05, 3: 0.05, 4: 0.05, 5: 0.05, 6: 0.05, 7: 0.05, },  # should be NK... but whatever.
              }


def model_path(env: Mapping[str, str] | None = None) -> str:
    source = os.environ if env is None else env
    return source.get("GTA5_KERAS_MODEL_PATH", "").strip() or DEFAULT_MODEL_PATH


def iter_chunks(directory: str) -> Iterator[Any]:
    """Yield each pickled validation chunk, one file in memory at a time."""

    for name in os.listdir(directory):
        if ".pickle" in name:
            with open(os.path.join(directory, name), "rb") as handle:
                yield pickle.load(handle)


def score_prediction(predicted: int, expected: int) -> tuple[int, float]:
    """Return (correct, closeness credit) for one predicted class."""

    if predicted == expected:
        return 1, 1.0
    return 0, close_dict[expected].get(predicted, 0.0)


def evaluate(model: Any, weights: list[float]) -> tuple[dict[int, int], float, float]:
    """Return the predicted-class counts, accuracy and closeness-weighted accuracy."""

    dist_dict = dict.fromkeys(range(len(weights)), 0)
    total = 0
    correct = 0
    closeness = 0.0
    for chunk in iter_chunks(validation_dir):
        for data in chunk:
            total += 1
            X = data[1] / 255.0
            y = data[0]

            batch = X.reshape(-1, X.shape[0], X.shape[1], X.shape[2])
            prediction = model.predict([batch])[0]
            if USE_WEIGHTS:
                prediction = np.array(prediction) * np.array(weights)

            predicted = int(np.argmax(prediction))
            dist_dict[predicted] += 1
            hit, credit = score_prediction(predicted, int(np.argmax(y)))
            correct += hit
            closeness += credit
    return dist_dict, round(correct / total, 3), round(closeness / total, 3)


def log_round(
    weights: list[float], dist_dict: dict[int, int], accuracy: float, closeness: float
) -> None:
    summary = (
        f"Real mobile2-32-batch-0001.hdf5 accuracy: {accuracy}. "
        f"Accuracy considering 'closeness': {closeness}"
    )
    print(30*"_")
    print("Weights:", weights)
    print(summary)
    print(dist_dict)
    print()

    with open('log.txt', "a") as f:
        f.write("Weights: "+str(weights))
        f.write('\n')
        f.write(summary + "\n")
        f.write("Distribution: "+str(dist_dict))
        f.write("\n")
        f.write("\n")
        f.write("\n")


def main() -> None:
    # Imported here so the module loads on machines without keras.
    import keras

    model = keras.models.load_model(model_path())
    weights = list(WEIGHTS)
    while True:
        dist_dict, accuracy, closeness = evaluate(model, weights)
        log_round(weights, dist_dict, accuracy, closeness)
        largest_key = max(dist_dict, key=lambda key: dist_dict[key])
        weights[largest_key] *= DECAY


if __name__ == "__main__":
    main()
