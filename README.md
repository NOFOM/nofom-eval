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

## Citation

When citing NOFOM Eval, credit the presentation that introduced the evaluation harness:

Dave Ojika. “NOFOM: A hardened execution harness for health-AI evaluation.” Conference presentation, GI-AI4H Benchmarking Challenge, Third Meeting of the Global Initiative on AI for Health, Hangzhou, China, 18 September 2026. Flapmax / NOFOM. [Session information](https://competition.aiforgood.itu.int/web/challenges/challenge-page/493/overview).

Software: Flapmax. *NOFOM Eval*, version 0.1.0. [Source repository](https://github.com/NOFOM/nofom-eval).

<!--
SPDX-FileCopyrightText: 2026 Flapmax (FLAPMX LLC)
SPDX-License-Identifier: BSD-3-Clause
-->
