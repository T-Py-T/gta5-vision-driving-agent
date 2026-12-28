# Offline Windows run evidence packet (template v1)

**Status:** unpopulated template. Nothing in this folder records a run, dataset,
model, score, or telemetry. It is not an acceptance gate or a `READY` claim.

This folder gives an operator a fixed shape for recording one local run of the
[Windows experiment workflow](../../docs/windows-workflow.md) on authorized
Windows hardware with a legally obtained copy of GTA V. The record holds hashes
and metadata, so a later reader can tell which code, environment, dataset, and
checkpoint a run used without the raw files ever entering Git.

## Files

| File | Purpose |
| --- | --- |
| [`manifest.schema.json`](manifest.schema.json) | JSON Schema (Draft 2020-12) for a run manifest |
| [`manifest.json`](manifest.json) | Unpopulated manifest: run fields are `null`, `status` is `template-unpopulated` |
| [`environment.json`](environment.json) | Unpopulated environment record with the scripts' default capture region and model input shape |

The headless regression suite (`python -m pytest tests -q`) checks that these
files parse, that `manifest.json` matches the schema, and that the template
stays unpopulated.

## Recording a local run

1. Copy this folder to a new folder outside the repository checkout. Leave
   `results/evidence-template-v1/` itself unchanged.
2. Work through [docs/windows-workflow.md](../../docs/windows-workflow.md):
   prepare the environment, check capture geometry, collect, balance, train,
   and run live inference with the `T` pause key verified.
3. In the copied `environment.json`, fill each `null` field. `field_notes`
   says what each one means. Replace `capture_region` if you changed it in
   `src/collect_data.py` or `src/test_model.py`.
4. In the copied `manifest.json`:
   - set `status` to `recorded-local-run`;
   - set `repository_commit` to the full commit from `git rev-parse HEAD` and
     `recorded_utc` to a UTC timestamp in the form `YYYY-MM-DDTHH:MM:SSZ`;
   - under `dataset`, record `batch_count`, the `frame_shape` read back from one
     batch, and in `sha256_manifest` the SHA-256 of a local checksum list with
     one line per `.npy` batch;
   - under `checkpoint`, record the architecture name and the SHA-256 of the
     checkpoint files;
   - under `protocol`, record whether the game ran windowed, whether the pause
     key was verified, the capture region, how the session started, and when
     the operator intervenes;
   - under `telemetry`, name the raw run log you kept and record its SHA-256.
5. Keep `action_classes` identical to `ACTION_LABELS` in
   [`src/policy.py`](../../src/policy.py). A different order means the model
   was trained against different keys.

On Windows, `Get-FileHash -Algorithm SHA256 <file>` in PowerShell prints a
digest; lower-case it before writing it into the manifest.

## What never goes into Git

- Raw `.npy` dataset batches.
- Model weights or checkpoint files.
- Credentials, game account details, or tokens.
- Unredacted desktop captures, screenshots, or gameplay video. Frames can show
  notifications, other windows, or account names.

Every `committed_to_git` field is `false` and the schema accepts no other
value. A record that needs a raw artifact refers to it by name and digest only.

## Claims stay off

`non_claims.claims_ready` and `non_claims.claims_benchmark_score` are `false`,
and schema v1 accepts no other value. The repository has no defined evaluation
protocol (see [docs/OPEN_PROBLEMS.md](../../docs/OPEN_PROBLEMS.md)), so a filled
record describes what ran, not how well it drove. Reporting an outcome would
first need an evaluation protocol that is defined, followed, and retained with
its raw outputs, and then a new schema version that can say so.

## Explicit non-claims

- This template is not `READY` and records no run.
- No score, metric, distance, accuracy, success rate, or driving-performance
  result is asserted or implied by its fields.
- Default values in `environment.json` come from the scripts' constants. They
  are not measurements of any machine.

See also the [quickstart evidence map](../../docs/QUICKSTART.md) and the
[roadmap](../../ROADMAP.md).
