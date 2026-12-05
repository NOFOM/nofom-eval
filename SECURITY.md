# Security and privacy

The standalone scorer reads trusted local files and produces aggregate results. The Docker path places the submitted image outside the trust boundary and relies on a trusted Linux host, trusted administrators and a patched local Docker daemon. Treat Docker socket access as privileged.

Configured model controls include no external network, read-only root and input, non-root UID/GID, dropped capabilities, no new privileges, CPU/memory/PID limits, digest pinning and a bounded output mount. The local CLI disables container log capture and therefore does not classify attempted egress from log signatures. Intermediate predictions are used in memory for scoring and removed from the per-run output as part of cleanup. Cleanup is best effort. Avoid persistence in backups or operator log pipelines if your approved retention policy requires it.

Keep labels outside mounts and use an operator-owned report directory. Aggregation alone can leak information on small cohorts or through repeated queries. The distribution is scoped to research and synthetic demonstrations. Clinical use requires independent validation, approved data rights and a disclosure, access and retention policy for the deployment.

Use the private security-reporting channel configured by the repository maintainers before public disclosure of a vulnerability. Include the affected version and a concise description. Keep patient material, credentials, private labels and model artifacts out of reports.

<!--
SPDX-FileCopyrightText: 2026 Flapmax (FLAPMX LLC)
SPDX-License-Identifier: BSD-3-Clause
-->
