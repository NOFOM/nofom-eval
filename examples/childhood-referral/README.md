# Synthetic childhood cancer referral demo

*This demonstration uses synthetic encounters, simulated reference labels and scripted predictions to verify evaluation functionality. No patient data or clinical model inference was involved. Results do not establish clinical effectiveness.*

From the repository root, run the following command. The replay uses only the Python standard library and runs offline.

```sh
python3 examples/childhood-referral/demo.py
```

[demo.py](demo.py) converts the two fictional formats in [encounters.json](synthetic/encounters.json) to a [shared index](synthetic/input/index.json) and verifies the conversion. The finding codes are placeholders. The script reads fixed answers from [response.json](synthetic/response.json) and simulated labels from [reference.json](synthetic/reference.json). The scale runs from 0 (scheduled) through 1 (priority) to 2 (immediate).

[grading.py](grading.py) computes agreement and quadratic weighted kappa on the 23 answered encounters. Coverage includes all 24. The confusion matrix in [expected.json](expected.json) uses reference levels as rows and scripted answers as columns, with an extra column for unanswered cases. A lower answer counts as under-prioritization and a higher answer as over-prioritization. The incomplete record stays unanswered. The script exits with an error if the report differs from the saved result.

To check coverage and exact agreement separately with the NOFOM Eval CLI, run the following command after the setup in the [main README](../../README.md). The CLI also reports overall accuracy across all 24 items (17/24). The replay adds the ordinal measures.

```sh
uv run --locked nofom-eval score --task examples/childhood-referral/synthetic \
  --labels examples/childhood-referral/synthetic/reference.json \
  --predictions examples/childhood-referral/synthetic/response.json --result referral-report.json
```
