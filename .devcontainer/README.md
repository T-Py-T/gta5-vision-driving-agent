# gta5-vision-driving-agent dev container

This dev container gives a reproducible Linux environment for the
`gta5-vision-driving-agent` project, with [uv](https://github.com/astral-sh/uv)
managing Python dependencies. It runs the headless checks only: screen capture
and key input need Windows and are not available inside the container.

## Features

- Python 3.11 (`python:3.11-slim` image)
- [uv](https://github.com/astral-sh/uv) from the uv dev container feature
- Dependencies installed from `uv.lock`, as pinned by `pyproject.toml`
- VS Code Python and Pylance extensions
- Port 8888 forwarded (for Jupyter, etc.)

## Usage

1. Open this folder in [VS Code](https://code.visualstudio.com/) with the
   [Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers).
2. Reopen in Container when prompted.
3. On first start, [`setup.sh`](setup.sh) runs `uv sync`, which installs the
   locked dependencies from `uv.lock`. Without a lockfile it falls back to
   `uv pip install -e .` from `pyproject.toml`. The locked set includes
   TensorFlow, so the first sync downloads several hundred megabytes.
4. Run the headless gate with `bash scripts/ci-local.sh`.

## Notes

- The workspace is mounted at `/workspace` inside the container.
- `setup.sh` does not install the `dev` extra. Run `uv sync --extra dev` to add
  pytest, Ruff, mypy, and pre-commit to the project environment.
- To add a dependency, run `uv add <package>`, which updates `pyproject.toml`
  and `uv.lock` together, then commit both files.
