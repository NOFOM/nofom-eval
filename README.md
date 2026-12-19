# NOFOM Eval

Flapmax develops NOFOM Eval, an evaluation toolkit for health AI research. It scores indexed classification predictions and exports a local aggregate JSON report. An optional Linux Docker workflow executes digest-pinned models before scoring. The standalone CLI has no FMAX dependency. An external orchestrator can invoke the same command.

## Run the synthetic example

Use Python 3.13 or newer and [uv](https://docs.astral.sh/uv/).

```sh
uv sync --locked
uv run --locked nofom-eval score --task examples/synthetic \
  --labels examples/synthetic/labels.json \
  --predictions examples/synthetic/predictions.json --result report.json
```

The example covers four of five indexed items and scores three correctly. The report records coverage (0.8), accuracy over all items (0.6), and accuracy among submitted predictions (0.75). An abstention counts as uncovered and lowers overall accuracy. The example uses abstract integer classes and provides an end-to-end software check.

See [operator documentation](docs/OPERATOR.md), [security](SECURITY.md), and [upstream attribution](NOTICE.md), and the [software bill of materials](sbom.cdx.json).

<a name="phase-1-retinal-benchmark"></a>

## Reference Benchmark: **Diabetic Retinopathy**

On 18 December 2026, NOFOM Eval returned **identical grades for all 30 images in each of eight paired runs**. We used the public [GI-AI4H IDRiD task](https://dev.oci.ai4h.net/evaluation/idrid-dr-grading) and selected a frozen [RetinaEdge-DR](https://github.com/stromplayz/retinaedge-dr-playground/tree/946bdc6c6a2d4f678795f26b451a837230a3132a) model. Each pair used the same container image digest, inputs and preprocessing in the plaintext control and the [sealed runner](https://github.com/NOFOM/nofom-eval/tree/436806c3a06d3df19910317544a67eb597fe3964).

| Measurement | Plaintext | Sealed | Δ (Sealed vs. Plaintext) |
|---|---:|---:|---:|
| Images graded per run | 30/30 | 30/30 | No change |
| Median inference per image | 3.859 ms | 3.889 ms | **+0.78%** |
| Median time for the full 30-image job | 3.089 s | 3.747 s | **+21.32%** |
| Median process CPU time per batch | 356.93 ms | 356.57 ms | −0.10% |
| Median peak process memory | 74.78 MiB | 74.75 MiB | −0.04% |
| Network traffic inside the model container | 0 bytes | 0 bytes | No change |

Percentage changes use unrounded medians. The eight standard pairs measured full job time, including local image pull, startup, validation and cleanup. The runner took a median 655 ms to detect container exit. Six separate profiling pairs measured inference time and resource use. Container traffic excludes host registry traffic.

### Separate optimization experiment

In [eight paired runs on a different worker](https://github.com/NOFOM/nofom-eval/actions/runs/50407389097), we compared the standard one-second polling interval with a completion notification that falls back to polling. Both used the same 30 images. The standard runner still uses polling.

| Measurement | Standard polling | Notification with polling fallback | Δ vs. standard polling |
|---|---:|---:|---:|
| Median time for the full 30-image job | 3.337 s | 2.868 s | **−14.1%** |
| Grades matching plaintext per run | 30/30 | 30/30 | No change |

### Scope of the results

These results measure agreement between execution modes. The public model produced only two distinct grades and its developers list IDRiD among their datasets. We did not use held-out grades. Clinical accuracy, official scoring and independent review are outside this provider-run comparison.

[Reproduction instructions](research/idrid/README.md) · [Primary benchmark run](https://github.com/NOFOM/nofom-eval/actions/runs/50406951587) · [Original benchmark code](https://github.com/NOFOM/nofom-eval/tree/ae762d87fe210bec1b3e58a222286e100ebb656d/research/idrid)

## Demo (Synthetic): Childhood Cancer Referral

NOFOM Eval maps two structured intake formats to a common encounter record. The demo compares each scripted referral with a simulated urgency label — scheduled, priority or immediate. One incomplete encounter remains unanswered and is flagged for human review.

*This demonstration uses synthetic encounters, simulated reference labels and scripted predictions to verify evaluation functionality. No patient data or clinical model inference was involved. Results do not establish clinical effectiveness.*

| Measurement | Result |
|---|---:|
| Synthetic encounters | 24 |
| Input formats | 2 |
| Ordered urgency categories | 3 |
| Assessment coverage | 23/24 (95.83%) |
| Exact agreement among answered encounters | 17/23 (73.91%) |
| Quadratic weighted kappa among answered encounters | 0.599 |
| Under-prioritized encounters | 3 |
| Over-prioritized encounters | 3 |
| Incomplete assessments | 1 |

Run the [reproducible demo](examples/childhood-referral/README.md) from the repository root with Python 3. It checks the results against the saved report before printing them.

```sh
python3 examples/childhood-referral/demo.py
```

## Citation

When citing NOFOM Eval, credit the presentation that introduced the evaluation harness:

Dave Ojika. “NOFOM: A hardened execution harness for health-AI evaluation.” Conference presentation, GI-AI4H Benchmarking Challenge, Third Meeting of the Global Initiative on AI for Health, Hangzhou, China, 18 September 2026. Flapmax / NOFOM. [Session information](https://competition.aiforgood.itu.int/web/challenges/challenge-page/493/overview).

Software: Flapmax. *NOFOM Eval*, version 0.1.0. [Source repository](https://github.com/NOFOM/nofom-eval).

<!--
SPDX-FileCopyrightText: 2026 Flapmax (FLAPMX LLC)
SPDX-License-Identifier: BSD-3-Clause
-->
