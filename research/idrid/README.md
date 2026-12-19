# Public retinal comparison for NOFOM Eval

This research test compares one frozen CPU image with the same image executed by the unchanged SealedRunner from [436806c](https://github.com/NOFOM/nofom-eval/tree/436806c3a06d3df19910317544a67eb597fe3964). It measures output agreement and cost. No answer key, clinical assessment, patient workflow, platform callback or independent review is involved.

## Reproduce the comparison

Use a disposable Linux x86-64 worker with Docker, cgroup v2, sudo, Python 3.13 and uv. From a full clone, run the commands below at the repository root. The separate worktree preserves the exact runner files checked by `runner_hashes.json`, including the original headers. The workflow also checks out this revision separately.

```sh
(
  set -eu
  work=$(mktemp -d)
  git worktree add --detach "$work/runner" 436806c3a06d3df19910317544a67eb597fe3964
  trap 'git worktree remove --force "$work/runner" && rmdir "$work"' EXIT
  NOFOM_SRC="$work/runner" bash research/idrid/run.sh "$PWD/retinal-docker.json"
)
```

Use a fresh output path for each run. The JSON contains aggregate diagnostics. Compare paired results within the same build, as the container digest may change on rebuild. The [primary trial](https://github.com/NOFOM/nofom-eval/actions/runs/50406951587) used [ae762d8](https://github.com/NOFOM/nofom-eval/tree/ae762d87fe210bec1b3e58a222286e100ebb656d/research/idrid). The current driver also runs the [timing experiment](https://github.com/NOFOM/nofom-eval/actions/runs/50407389097) after the standard comparison.

## Scope and controls

Only run the bundled, hash-checked public workload. The driver creates a fresh scratch mount, resolves a Debian base, builds a public test image, pushes it to a temporary loopback registry and removes the model image between runs. Use an ephemeral worker since registry storage and build cache can outlive an image reference. The result is aggregate diagnostic data. Do not use the profiling path with private or untrusted assets.

The plaintext control keeps external networking disabled and runs under a non-root identity. It has no NOFOM compute caps. Both paths run one CPU inference thread with the same image digest. One warm-up pair precedes eight measured pairs. The standard runner path disables log capture and accepts the normal predictions file. The six separate profiling pairs use an instrumented mirror of the same settings to report in-process costs. They do not extend the runner contract. Image pull, startup, polling lag, execution and cleanup have different timing boundaries. Only a custodian can confirm official task scores and platform integration.

Public images come from the [OCI task fixture](https://github.com/FG-AI4H/oci-platform/tree/bb6c9cdaa25e0fd4ddf9f7c51910690867a50107/packages/database/seed/fixtures/idrid-grading-demo), a resized subset of [IDRiD](https://doi.org/10.3390/data3030025), Prasanna Porwal et al., under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The 30 public JPEGs are indexed without modification and preprocessed in memory.

The research model comes from [RetinaEdge-DR](https://github.com/stromplayz/retinaedge-dr-playground/tree/946bdc6c6a2d4f678795f26b451a837230a3132a), S5-Fusion Soup QDQ, under the accompanying MODEL-LICENSE. The source mentions IDRiD and overlap cannot be excluded. The fixed preprocessing and argmax used here define an engineering workload only. Use no results for clinical decisions. The [ONNX Runtime header](https://github.com/microsoft/onnxruntime/blob/v1.21.0/include/onnxruntime/core/session/onnxruntime_c_api.h) is MIT-licensed by Microsoft.

The companion profiling runs also read numeric Linux cgroup v2 counters and network interface totals inside the container after prediction. They exclude teardown. Host loopback receive deltas during a registry pull are shared host observations, not model egress or external traffic. Model process CPU and RSS and cgroup counters have different scopes. Do not sum them.

## Supplemental timing experiment

A separate comparison exercises the ordinary polling implementation and a research-only completion wake-up with the same digest. The experiment supplies the runner's sleep callback with a bounded notification wait, using a real Docker wait in a separate observer thread. Polling is retained when a notification is absent. The operator still refreshes the state, enforces the existing checks and prunes after execution. Only this timing arm temporarily adapts a function binding in a single-use serial process. No source in the pinned runner changes. One warm-up is excluded and arm order is balanced across eight pairs. This experiment does not change the declared route. Before adopting it, qualify disconnects, failure paths, concurrency, deadline behavior and cleanup independently.
