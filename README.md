# NOFOM Eval

NOFOM Eval is an evaluation toolkit for health AI research. It scores indexed classification predictions and exports a local aggregate JSON report. An optional Linux Docker workflow executes digest-pinned models before scoring. The standalone CLI has no FMAX dependency. An external orchestrator can invoke the same command.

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
