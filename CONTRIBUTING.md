# Contributing

> Tip-cite bank: base main `9d13043` + this PR pending Steward; provenance only; never
> `READY`.

Thanks for helping improve this legacy Windows vision-driving experiment. Keep
changes focused, reviewable, and honest about what the repository can support.

## Before opening a pull request

- Start from the current `main` branch and use a short branch name that
  describes the change.
- Keep one concern per pull request and explain the files, behavior, or
  documentation affected.
- Do not commit credentials, local datasets, model weights, generated output,
  local environments, or editor settings. Report security issues via
  [SECURITY.md](SECURITY.md), not a public issue with exploit details.
- Preserve third-party notices and licensing terms when changing upstream-
  derived code or assets.

## Evidence and claims

Read [README — Evidence status](README.md#evidence-status) and the
[quickstart evidence map](docs/QUICKSTART.md) before describing results. Do not
claim benchmark scores, driving performance, or `READY` status that the
retained evidence does not support. A local Windows run is recorded in a copy
of the [offline run evidence template](results/evidence-template-v1/README.md)
kept outside the repository, never in the template folder itself.

## Local validation

Run both before you commit and again before you open or update a pull request:

```bash
bash scripts/ci-local.sh
pre-commit run --all-files
```

`scripts/ci-local.sh` is the same headless gate the pull-request workflow runs;
[README — Local validation](README.md#local-validation) lists its steps. The
pre-commit hooks check YAML and TOML syntax, lint Python with Ruff, scan for
secrets, and compile `src` and `tests`. Install them once with
`pre-commit install` to run them on every commit.

For Windows capture or keyboard control changes, also review
[docs/windows-workflow.md](docs/windows-workflow.md) and note machine-specific
assumptions in the pull request.

## Pull requests

1. Describe the change, its evidence, and the validation you ran.
2. Add or update tests for executable behavior; keep documentation aligned with
   what you can support.
3. Paste the passing local `scripts/ci-local.sh` output, then wait for
   pull-request checks to pass before requesting merge.
