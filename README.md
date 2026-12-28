# GTA V Vision Driving Agent

[![Headless policy checks](https://github.com/T-Py-T/gta5-vision-driving-agent/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/T-Py-T/gta5-vision-driving-agent/actions/workflows/test.yml?query=branch%3Amain)

Checks run on pull requests to `main` through [`scripts/ci-local.sh`](scripts/ci-local.sh), not on every push. The badge can show an old result, and it stays stale whenever GitHub Actions billing is paused for this repository. Run the script locally for the current state.

**Watch the game. Copy the keys. Drive with nothing but pixels.**

This is an imitation-learning loop for Grand Theft Auto V that never reads game memory and never calls a mod API. It screenshots the window, learns which of nine keyboard actions you were holding, and later presses those same keys. When the picture stops changing, it assumes the car is stuck and tries to reverse out.

You can run the piece that does not need the game in about a minute. The piece that drives needs Windows, your own copy of GTA V, and a dataset you record yourself. No weights ship here, and no drive has been retained.

<a id="evidence-status"></a>

## No driving result lives in this repository

There is no published score, distance, success rate, or video. The tree has no model weights and no gameplay footage. Training captures are local `.npy` files and are not committed. Nothing in a filename, a comment, or a checkpoint that is not in this tree should be treated as a result, because no evaluation run is retained here.

What you can verify today is the action encoding, the configuration, motion, and input helpers around it, and that the Python sources parse. That is the demo below. It is not a driving benchmark.

## Why try it

Most driving agents hide behind a simulator API. This one is the opposite experiment: the only sensor is a screen rectangle, and the only actuator is W, A, S, and D. The interesting part is the seam between a nine-class convolutional policy and a hand-written recovery behavior that does not trust the network when the car stops moving.

The code is legacy and rough. It is still a complete loop, and the contract that turns keys into labels is small enough to test with no dependencies.

## Contents

- [How a frame becomes a keypress](#how-a-frame-becomes-a-keypress)
- [The nine actions](#the-nine-actions)
- [Worked example](#worked-example)
- [The demo you can run](#local-validation)
- [Quickstart evidence map](docs/QUICKSTART.md)
- [Offline run evidence template](results/evidence-template-v1/README.md)
- [Getting started](#getting-started)
- [Windows and GTA V](#windows-and-gta-v)
- [Known rough edges](#known-rough-edges)
- [Contributing](#contributing)
- [License](#license)

## How a frame becomes a keypress

```text
screen region (0, 40) → (1920, 1120)
        │
        ▼
resize to 480×270, BGR → RGB
        │
        ├── recorded with the keys you were holding
        │         │
        │         ▼
        │    last 50 frames of each batch held out
        │         │
        │         ▼
        └── TFLearn Inception-v3, nine outputs
                  │
                  ▼
        scores × a fixed bias, then argmax
                  │
                  ▼
        PressKey / ReleaseKey, plus stuck recovery
```

**Record.** [`src/collect_data.py`](src/collect_data.py) grabs that 1080p region under the title bar, resizes each frame to 480×270, and stores the frame with a nine-class label. Every 500 pairs it writes a numbered `.npy` batch into `GTA5_DATA_DIR` (default `data`). `T` pauses.

**Label.** [`src/policy.py`](src/policy.py) is dependency-free. Unsupported combinations, including W and S together, become `no-key`, so a label always has exactly one `1`.

**Train.** [`src/train_model.py`](src/train_model.py) walks the batches in `GTA5_DATA_DIR`, holds out the last 50 frames of each file, saves the model under `GTA5_MODEL_NAME`, and fits the TFLearn Inception-v3 alias of `inception_v3` in [`src/models.py`](src/models.py). That file still contains thirteen architecture functions (AlexNet, ResNeXt, Inception-v3 in 2D and 3D, an LSTM variant, and several sentnet nets). [`src/xception.py`](src/xception.py) is a separate Keras experiment and is not what the drive script loads.

**Drive.** [`src/test_model.py`](src/test_model.py) loads the model named by `GTA5_MODEL_NAME`, predicts, then scales the nine scores before the argmax:

```python
ACTION_WEIGHTS = (4.5, 0.1, 0.1, 0.1, 1.8, 1.8, 0.5, 0.5, 0.2)
mode_choice = select_weighted_action(prediction)  # argmax of prediction × ACTION_WEIGHTS
```

Forward is multiplied by 4.5, the two forward diagonals by 1.8, and reverse and the pure turns by 0.1. That vector is a hand-tuned correction, not something the network learned.

**Recover.** [`src/motion.py`](src/motion.py) counts pixels that changed. The drive loop keeps the last 25 counts and, once all 25 are in and their average is below 800, runs a short reverse-and-turn escape. After an escape it keeps only the newest two counts, so it cannot fire again on the next still frame. [`tests/test_motion.py`](tests/test_motion.py) checks the pixel count and that window headlessly; the escape itself has not been run in a game from this tree.

## The nine actions

| Index | Action | Keys |
| --- | --- | --- |
| 0 | `forward` | W |
| 1 | `reverse` | S |
| 2 | `left` | A |
| 3 | `right` | D |
| 4 | `forward-left` | W + A |
| 5 | `forward-right` | W + D |
| 6 | `reverse-left` | S + A |
| 7 | `reverse-right` | S + D |
| 8 | `no-key` | — |

A model trained against a different order will press the wrong keys. The tests exist to stop that from drifting.

## Worked example

From the repository root, with Python 3.11 or 3.12 and no third-party packages:

```python
from src.policy import ACTION_LABELS, keys_to_output

ACTION_LABELS
# ('forward', 'reverse', 'left', 'right', 'forward-left',
#  'forward-right', 'reverse-left', 'reverse-right', 'no-key')

keys_to_output(["W", "D"])   # accelerate through a right turn
# [0, 0, 0, 0, 0, 1, 0, 0, 0]

keys_to_output(["W", "S"])   # gas and brake together is not a class
# [0, 0, 0, 0, 0, 0, 0, 0, 1]
```

That vector is the training target for a frame, and it is the order `test_model.py` reads back out of the network.

<a id="local-validation"></a>

## The demo you can run

This is the headless path. It does not launch GTA V, import TensorFlow, capture the screen, or send a key.

```bash
bash scripts/ci-local.sh
```

Use Python 3.11 or 3.12. [`pyproject.toml`](pyproject.toml) requires `>=3.11,<3.13`. The script needs [uv](https://github.com/astral-sh/uv), or a `python3` that already has pytest, NumPy, `opencv-python-headless`, pandas, Ruff, and mypy. In order, it:

1. checks that `uv.lock` matches `pyproject.toml`, without downloading the TensorFlow wheels;
2. runs every test under [`tests/`](tests/) with `pytest==8.4.2`;
3. lints `src` and `tests` with Ruff;
4. type-checks `src/policy.py`, `src/config.py`, and the tests with mypy; and
5. compiles every file under `src/` and `tests/`.

[CI](.github/workflows/test.yml) runs the same script on Python 3.11 for pull requests. A clean run ends like this:

```text
==> pytest tests
........................................................................ [ 73%]
..........................                                               [100%]
98 passed in 0.35s
==> ruff check src tests
All checks passed!
==> mypy src/policy.py src/config.py tests
Success: no issues found in 8 source files
==> compileall src tests
==> headless gate passed
```

Each test module checks one contract or helper:

| Module | What it checks |
| --- | --- |
| [`test_policy.py`](tests/test_policy.py) | Keys to the nine-class one-hot label, including unsupported combinations |
| [`test_config.py`](tests/test_config.py) | `GTA5_*` settings, batch file naming, and that the scripts import without running or touching Windows |
| [`test_motion.py`](tests/test_motion.py) | Changed-pixel counts, the 25-frame stuck window, and the action weighting |
| [`test_input_helpers.py`](tests/test_input_helpers.py) | The key events `directkeys.py` and `keys.py` build, with `SendInput` replaced by a recorder |
| [`test_evidence_template.py`](tests/test_evidence_template.py) | The evidence template stays unpopulated, the PR template has no YAML front matter, and docs links and anchors resolve |
| [`test_lockfile.py`](tests/test_lockfile.py) | `uv.lock` meets the patched dependency floors and workflow actions pin full commit SHAs |

These are inspectable checks of the code around the model. They are not a driving benchmark, and none of them loads a model or plays the game.

`tests/test_policy.py` alone needs nothing but pytest: `python -m pytest tests/test_policy.py -q`.

There is no screenshot in this repository, so there is nothing to show for a drive. If you want to see the car move, that only happens on the Windows path below, and only after you record data and train a model that this tree does not contain.

## Getting started

```bash
git clone https://github.com/T-Py-T/gta5-vision-driving-agent.git
cd gta5-vision-driving-agent
python -m pytest tests/test_policy.py -q
```

The policy module imports nothing outside the standard library. The rest of the project declares TensorFlow, TFLearn, OpenCV, NumPy, pandas, and pynput:

```bash
uv sync --extra dev
```

That install was not executed while writing this page. TFLearn is unmaintained, and whether it imports on a current TensorFlow wheel depends on the Python version you pin. Treat a successful import as something you have to confirm locally, then keep the lockfile.

## Windows and GTA V

**Not run from this checkout.** Capture and keyboard control import `win32gui`, `win32ui`, `win32con`, and `win32api` from pywin32, which `pyproject.toml` does not declare. They will not start on macOS or Linux. You also need a legally obtained copy of GTA V and a display. This repository ships neither.

The scripts read their data folder and model names from `GTA5_*` environment settings, so you do not edit source to point them at your files. The settings and their defaults are listed in [`docs/windows-workflow.md`](docs/windows-workflow.md#configuration). Read each script before you run it.

```powershell
$env:GTA5_DATA_DIR = "D:\gta5\data"
$env:GTA5_MODEL_NAME = "pygta5-inception-v3"
uv run python src/collect_data.py
uv run python src/train_model.py
uv run python src/test_model.py
```

Before recording, match `CAPTURE_REGION` in `collect_data.py` to your window. Collection starts at the first unused batch number, so it never overwrites a batch. `train_model.py` and `test_model.py` stop with an error naming `GTA5_MODEL_NAME` when it is unset, before they build a model or capture the screen. To continue training from an earlier model, also set `GTA5_LOAD_MODEL=1` and `GTA5_PREV_MODEL`.

`test_model.py` sends virtual key events to whatever window is focused. If GTA V loses focus, the agent types into something else. Use a windowed session, start somewhere harmless, confirm `T` pauses, and keep a way to kill the process.

More of the same path is in [`docs/windows-workflow.md`](docs/windows-workflow.md). To keep a record of a run without committing its data, copy the [offline run evidence template](results/evidence-template-v1/README.md).

## Known rough edges

These boundaries remain. They are documented so the next person does not have to rediscover them.

- **Windows only.** Screen capture and key input use the Win32 API through pywin32, which `pyproject.toml` does not declare. On macOS or Linux only the headless checks run.
- **Unmaintained TFLearn.** Training and driving need TFLearn on top of TensorFlow. Whether the locked wheels import together has not been confirmed from this tree. `models.py` and [`src/xception.py`](src/xception.py) are linted and compiled here, never run.
- **Capture geometry in source.** The capture region and frame size are constants in `collect_data.py` and `test_model.py`, not settings. Edit them to match your window.
- **Three-class leftovers.** [`src/training/create_training_data.py`](src/training/create_training_data.py) still captures an 800×600 region, converts to grayscale, resizes to 160×120, and emits a three-class `[A, W, D]` vector. [`src/training/balance_data.py`](src/training/balance_data.py) still balances left / forward / right. Neither matches the nine-class 480×270 pipeline. Run them from the repository root as `python -m src.training.create_training_data` and `python -m src.training.balance_data`.
- **No data, weights, or evaluation.** No dataset, model weights, or driving evaluation is committed, so nothing here shows how well the agent drives.

Fixed since earlier versions of this list: the hard-coded `X:/` and `J:/` dataset drives, the empty checkpoint loaded on import by `train_model.py` and `test_model.py`, the `delta_count` `NameError` on the stuck-car path, the undeclared `tqdm` import in `train_model.py`, the missing `tf` import and undefined `n` in `models.py`, NumPy 2's removed `fromstring` in `grabscreen.py`, and the Python 3.11 `isAlive()` and `0x` hex parsing breaks in `keys.py`. Headless tests cover the configuration, stuck-window, and key-parsing fixes. The `grabscreen.py` and `models.py` fixes are only linted and compiled.

## Contributing

Issues and pull requests are welcome. Branch from `main`, keep one concern per pull request, and run `bash scripts/ci-local.sh` and `pre-commit run --all-files` before opening it. Do not commit datasets, weights, or screen recordings. Do not add a driving score unless the run that produced it is committed with it.

Details are in [`CONTRIBUTING.md`](CONTRIBUTING.md). Also see [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md), [`SECURITY.md`](SECURITY.md), and [`SUPPORT.md`](SUPPORT.md).

## License

Repository-specific additions are [MIT](LICENSE).

This project started from the [`Sentdex/pygta5`](https://github.com/Sentdex/pygta5) tutorial code. `src/models.py` keeps Google's Apache-2.0 notice, and `src/motion.py` keeps Noah Spurrier's ISC-style notice. The MIT license does not relicense those files. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Not affiliated with or endorsed by Rockstar Games. No game assets are included. You need your own copy of GTA V.

| Also in the tree | |
| --- | --- |
| [docs/QUICKSTART.md](docs/QUICKSTART.md) | What runs headlessly and what needs a private Windows setup |
| [docs/windows-workflow.md](docs/windows-workflow.md) | Windows experiment notes and the `GTA5_*` settings |
| [results/evidence-template-v1/README.md](results/evidence-template-v1/README.md) | Unpopulated template for recording a local Windows run |
| [docs/OPEN_PROBLEMS.md](docs/OPEN_PROBLEMS.md) | Why no result is published |
| [ROADMAP.md](ROADMAP.md) | Planned work |
| [CHANGELOG.md](CHANGELOG.md) | Merged changes on `main` |
