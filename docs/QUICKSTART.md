# Quickstart evidence map

**Status:** reviewer guide. This page routes a reader through what the repository
can show today. It is not an acceptance gate, scorecard, release declaration, or
`READY` claim.

A reviewer can finish the headless part of this page in under five minutes with
Python 3.11 or 3.12 and no GTA V install. Everything past that line needs a
private, authorized Windows setup that this repository does not supply.

## Two kinds of surface

- **Inspectable headlessly.** The nine-action policy contract, the `GTA5_*`
  configuration, the motion and stuck-window helpers, the key-event builders,
  their regression tests, the evidence packet template, and a lint, type, and
  syntax check of the sources. These run on macOS, Linux, or Windows without
  TensorFlow, a display, or the game.
- **Requires a private Windows setup.** Screen capture, dataset collection,
  training, and live keyboard control. These need Windows, a legally obtained
  copy of GTA V, a display, and a dataset the operator records. No dataset,
  weights, gameplay recording, or evaluation run is retained here.

## Evidence map

Run the commands from the repository root.

| Surface | Command | Expected output | Explicit non-claims |
| --- | --- | --- | --- |
| Full local headless gate | `bash scripts/ci-local.sh` | `uv lock --check` resolves, every test reports `passed`, Ruff prints `All checks passed!`, mypy prints `Success`, and the script ends with `headless gate passed` and exit status `0`. | Does not launch GTA V, install or import TensorFlow, capture the screen, or send a key. Not a driving result. |
| Headless regression suite | `python -m pytest tests -q` (needs pytest, NumPy, `opencv-python-headless`, and pandas) | Every collected test reports `passed`; the summary line shows no failures or errors. | Covers the action encoding, configuration, motion helpers, key-event builders, and the static evidence template. Does not validate capture, training, checkpoints, or keyboard delivery to the game. |
| Source syntax check | `python -m compileall -q src` | No output and exit status `0` when every file under `src/` parses. | Parsing is not importing: the Windows and TensorFlow modules are not executed. |
| Offline Windows run evidence packet template | Read [`../results/evidence-template-v1/README.md`](../results/evidence-template-v1/README.md); the regression suite validates the template files | `manifest.json` reads `"status": "template-unpopulated"` with `null` run fields and `"claims_ready": false`. | The template is empty on purpose. It records no run, dataset, model, score, or telemetry. |
| Live Windows capture, training, and control workflow | Follow [windows-workflow.md](windows-workflow.md) on authorized Windows hardware | Not run from this repository. An operator's own run produces local batches and checkpoints that stay outside Git. | No live run is retained or implied. The workflow is an experiment guide, not evidence that the closed loop works. |

`scripts/ci-local.sh` is the same script the pull-request workflow runs, and it
runs the whole `tests/` suite. Each test module is listed in
[README — Local validation](../README.md#local-validation).

## Where to read next

- [windows-workflow.md](windows-workflow.md): the staged Windows experiment
  guide for capture, training, and live control.
- [OPEN_PROBLEMS.md](OPEN_PROBLEMS.md): the unresolved evidence boundaries and
  held decisions that explain why no result is published.
- [../ROADMAP.md](../ROADMAP.md): planned work derived from those boundaries.
- [../results/evidence-template-v1/README.md](../results/evidence-template-v1/README.md):
  how an operator records a local Windows run without committing raw data.

## Explicit non-claims

- Nothing on this page is `READY`.
- No score, metric, distance, accuracy, success rate, or driving-performance
  result is asserted.
- No live GTA V run, trained model, dataset, or evaluation telemetry is inferred
  from passing headless checks.
- Passing the headless gate does not authorize live keyboard control.
