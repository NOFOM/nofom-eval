# Operator guide

## Data and reports

The task directory contains an `index.json` with `numClasses` (an integer of at least two) and an `items` array of up to 100,000 unique IDs. Entries may also be objects with an `id`. Labels and predictions each use an object of the form `{"predictions":{"example-1":0}}`. Reference labels cover every item. A prediction file may omit items but must contain at least one valid item. Integer classes start at zero. Unknown IDs, duplicate prediction keys and out-of-domain values fail validation.

Report schema version 1 exports total items, predicted items, correct items, coverage and both accuracy denominators. Failure reports from container execution contain a classified failure code. Reports are written to a new operator-only file. The standalone scorer reads local files and uses no cloud service. FMAX can orchestrate the same CLI externally. An FMAX adapter and the clinical canonical schema remain outside this build.

## Linux Docker

Use an isolated Linux host and local Unix-socket Docker daemon with memory, swap, CPU quota and PID controls. Provide an operator-owned 0700 tmpfs mount with capacity up to 64 MiB. Run preflight and then the existing verification workflow on the same host as the daemon and bind mounts.

```sh
uv run --locked nofom-eval --preflight --output-root /path/to/private-tmpfs
bash scripts/verify.sh --full /path/to/private-tmpfs synthetic-docker-report.json
```

For an evaluation, provide a dispatch conforming to `SealedRunMessage` and set `routeVersion` to `nofom-eval-0.1.0`. The CLI expects the task under `--input-root` and requires `--labels` outside the input and output mounts. The image reference must be digest pinned. The local CLI makes no callback. Use the included demo for the full example with a throwaway loopback registry. Keep model images, benchmark inputs and report paths under operator control.

The inherited queue worker can be called explicitly as `python -m nofom_eval.worker`; it has its own AWS-backed deployment and outbox workflow. The standalone path requires neither AWS service credentials nor the upstream application.

<!--
SPDX-FileCopyrightText: 2026 Flapmax (FLAPMX LLC)
SPDX-License-Identifier: BSD-3-Clause
-->
