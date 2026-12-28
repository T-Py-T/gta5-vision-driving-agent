# Windows experiment workflow

The full vision-driving loop must run on Windows because it captures a desktop
region and emits virtual key events. Work through the stages separately; do not
start live control until capture geometry and the pause control have been
checked in a safe game session.

For what can be checked without Windows or the game, start with the
[quickstart evidence map](QUICKSTART.md). To keep a record of a run without
committing its data, copy the
[offline run evidence template](../results/evidence-template-v1/README.md).

## Configuration

The collect, balance, train, and drive scripts read their data and model
locations from environment settings, resolved by
[`src/config.py`](../src/config.py). Every path setting is optional, so a fresh
checkout runs without editing source. A blank value counts as unset, and an
invalid value stops the script with an error that names the setting.

| Setting | Default | Used by | Meaning |
| --- | --- | --- | --- |
| `GTA5_DATA_DIR` | `data` in the working directory | `collect_data.py`, `train_model.py` | Folder of numbered `training_data-<n>.npy` batches |
| `GTA5_BALANCED_FILE` | `training_data.npy` in the working directory, or in `GTA5_DATA_DIR` when that is set | `training/create_training_data.py`, `training/balance_data.py` | Single three-class sample file the legacy scripts append to and balance |
| `GTA5_FILE_I_END` | `1860` | `train_model.py` | Highest batch number to read; missing numbers are skipped |
| `GTA5_MODEL_NAME` | none; required | `train_model.py`, `test_model.py` | Name the model is saved under and loaded from |
| `GTA5_PREV_MODEL` | none; required when `GTA5_LOAD_MODEL` is on | `train_model.py` | Earlier model to load before training continues |
| `GTA5_LOAD_MODEL` | off | `train_model.py` | `1`, `true`, `yes`, or `on` loads `GTA5_PREV_MODEL` first; `0`, `false`, `no`, or `off` starts fresh |

The separate Keras experiment in `src/weighting_class_distributor.py` reads
`GTA5_KERAS_MODEL_PATH` for the model it scores.

In PowerShell, `$env:` settings last for the current session:

```powershell
$env:GTA5_DATA_DIR = "D:\gta5\phase7"
$env:GTA5_FILE_I_END = "120"
$env:GTA5_MODEL_NAME = "pygta5-inception-v3"
$env:GTA5_LOAD_MODEL = "1"
$env:GTA5_PREV_MODEL = "pygta5-inception-v2"
```

`Remove-Item Env:GTA5_LOAD_MODEL` clears one setting again.

## 1. Prepare the environment

Use Python 3.11 or 3.12, as `pyproject.toml` requires, and install the project
with its development tools:

```powershell
git clone https://github.com/T-Py-T/gta5-vision-driving-agent.git
Set-Location gta5-vision-driving-agent
uv sync --extra dev
uv run pytest tests -q
```

TensorFlow and TFLearn compatibility can vary by Python version. Preserve a
working lockfile and environment once the historical model stack imports
successfully. Screen capture and key input also need pywin32, which
`pyproject.toml` does not declare.

## 2. Check capture geometry

The original scripts assume a 1920 by 1080 game view and crop the desktop from
`(0, 40)` to `(1920, 1120)`. These values are constants, not settings. Update
them for the current monitor and window layout before collecting data:

- [`src/collect_data.py`](../src/collect_data.py): `CAPTURE_REGION`
- [`src/test_model.py`](../src/test_model.py): `GAME_WIDTH`, `GAME_HEIGHT`, and
  the capture region built from them

Use a windowed game session first. Confirm that the captured frame contains the
road view and no private desktop content before saving a batch.

## 3. Collect demonstrations

```powershell
uv run python src/collect_data.py
```

The collector labels each frame from the currently pressed W, A, S, and D keys.
Press `T` to pause or resume collection. Each batch contains 500 frame-label
pairs in a NumPy file in `GTA5_DATA_DIR`. Numbering starts at the first unused
batch number, so an existing batch is never overwritten. Store these files
outside Git; gameplay captures may be large and can contain on-screen personal
information.

## 4. Train

Set `GTA5_MODEL_NAME`, and `GTA5_FILE_I_END` if you recorded fewer than 1860
batches, then run:

```powershell
uv run python src/train_model.py
```

The script stops with an error naming `GTA5_MODEL_NAME` if it is unset, before
it builds the model. To continue from an earlier model, also set
`GTA5_LOAD_MODEL=1` and `GTA5_PREV_MODEL`.

Keep the nine output classes in the same order as
[`src/policy.py`](../src/policy.py). A model trained against a different label
order will send the wrong controls.

The three-class scripts in `src/training/` predate the nine-class pipeline and
do not feed `train_model.py`. Run them from the repository root as modules:

```powershell
uv run python -m src.training.create_training_data
uv run python -m src.training.balance_data
```

## 5. Run live inference

Set `GTA5_MODEL_NAME` to a compatible trained model. Start GTA V in the tested
window layout, keep the window in focus, and leave a safe area in the game
before running:

```powershell
uv run python src/test_model.py
```

The script checks `GTA5_MODEL_NAME` before it loads the capture and key modules,
so a missing setting stops it before anything is sent. Press `T` to pause the
loop; pausing releases W, A, S, and D. Be prepared to terminate the Python
process if the game loses focus or the pause key is not detected. The script can
issue W, A, S, and D events to whichever window receives them.

## What the headless tests cover

`bash scripts/ci-local.sh` runs every test under `tests/`:

- `tests/test_policy.py`: the one-hot action encoding for straight, reverse,
  turns, diagonals, unsupported combinations, and no-key input.
- `tests/test_config.py`: the settings above, batch numbering and saving, the
  three-class balancing, and that the scripts import without running.
- `tests/test_motion.py`: changed-pixel counts, the 25-frame stuck window, and
  the action weighting in the drive loop.
- `tests/test_input_helpers.py`: the key events `directkeys.py` and `keys.py`
  build, with `SendInput` replaced by a recorder.
- `tests/test_evidence_template.py`: the evidence template stays unpopulated
  and the docs links resolve.

They do not validate screen capture, TensorFlow/TFLearn compatibility,
checkpoint quality, driving performance, or keyboard delivery to the game.
