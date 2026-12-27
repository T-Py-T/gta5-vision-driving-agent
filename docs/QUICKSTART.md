# Five-minute review without GTA V

Run both checks from the repository root with [Python 3.11 or 3.12](../pyproject.toml).
If you need pytest, run `python -m pip install pytest==8.4.2` in a virtual
environment to match the [CI script](../scripts/ci-local.sh). You can skip the
training dependencies. Neither check captures the screen or sends keystrokes.

| What to check | Command | Expected output | What remains untested |
| --- | --- | --- | --- |
| [Nine-action encoding](../tests/test_policy.py) | `python -m pytest tests/test_policy.py -q` | `2 passed` | Model predictions and keyboard delivery |
| [Python syntax](../src/) | `python -m compileall -q src` | No output, exit code `0` | Imports and runtime errors |

The tests check that W and S together produce the same `no-key` label as
empty input. You can trace that fallback in [`keys_to_output`](../src/policy.py).
For an example of a bug that passes compilation, see the
[undefined `delta_count` in the recovery loop](../README.md#known-rough-edges).

## What needs a separate run

Screen capture, live keyboard input, and recovery need a private, authorized
Windows session. The [Windows workflow](windows-workflow.md) explains how to
check the capture area and pause control before sending keys.

The [repository](../README.md#evidence-status) contains no training data,
weights, or recorded evaluation. Neither check establishes driving performance
or readiness. See [open problems](OPEN_PROBLEMS.md) for missing evidence and
the [roadmap](../ROADMAP.md) for planned work.
