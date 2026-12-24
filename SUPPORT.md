# Support

> Tip-cite: merge tip `a0992d5f` + PR #26. Steward resolves after merge; no `READY` claim.

This document describes where to get help and what the repository supports. It
is not a performance report or a readiness certification, and it sets no
response-time commitment.

## Where to go

| Need | Channel |
| --- | --- |
| A question, a documentation fix, or a reproducible bug | [GitHub issues](https://github.com/T-Py-T/gta5-vision-driving-agent/issues) |
| A proposed change | [Pull requests](https://github.com/T-Py-T/gta5-vision-driving-agent/pulls), following [CONTRIBUTING.md](CONTRIBUTING.md) |
| A security vulnerability | Private reporting as described in [SECURITY.md](SECURITY.md); never a public issue |
| How review and stewardship work | [GOVERNANCE.md](GOVERNANCE.md) |

Before opening an issue, the [quickstart evidence map](docs/QUICKSTART.md)
shows which checks run headlessly and what each one does not show.

## Writing a useful report

- Name the operating system, Python version, the exact command, and the
  observed output.
- Say whether the report concerns the headless checks or a private Windows run.
- For a Windows run, describe it with the fields of the
  [evidence packet template](results/evidence-template-v1/README.md) where they
  apply.
- Do not attach credentials, datasets, model weights, or unredacted desktop
  captures.

## What is not supplied

GTA V, Windows capture and input behavior, trained weights, gameplay
recordings, and driving evaluation are not supplied or certified by this
repository. The retained evidence does not establish a benchmark score or a
driving-performance result. Do not infer a score, driving performance, or
`READY` status from the source, setup instructions, tests, or demo path.

When reporting results, keep observed local behavior separate from claims
about benchmark scores, driving performance, or readiness.
