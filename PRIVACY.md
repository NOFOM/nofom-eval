# NOFOM Eval privacy statement

Flapmax (FLAPMX LLC) is organized in Delaware, United States. This statement covers the standalone research CLI and its optional local Linux Docker execution mode.

The operator supplies indexed inputs, reference labels and predictions. Use synthetic or non-identifying data. The software requires no account or personal information for this workflow. Operators are responsible for checking inputs for identifiers, including filenames and item IDs.

The scorer reads local files and writes an aggregate JSON report to the operator’s chosen location. The optional model runner mounts local inputs into an isolated container. Intermediate predictions may exist during execution. Cleanup is best effort. The operator controls access, retention, deletion and backups. Small cohorts and repeated queries can reveal information even in aggregate results.

The standalone workflow has no callback to Flapmax. The separately invoked AWS queue worker and any operator-managed deployment require their own assessment of data flows and legal obligations. Do not send patient data in project issues or support requests.

The CLI example uses synthetic inputs. The separate [retinal benchmark](research/idrid/README.md) retrieves public research assets and publishes aggregate diagnostics in GitHub Actions. The model executes offline. Use only the specified public assets in that workflow. Before any deployment involving personal or clinical data, the deploying organization must assess applicable law, authorization, safeguards, retention and disclosure for its intended use.

See [security and privacy controls](SECURITY.md) and the [operator guide](docs/OPERATOR.md).

<!--
SPDX-FileCopyrightText: 2026 Flapmax (FLAPMX LLC)
SPDX-License-Identifier: BSD-3-Clause
-->
