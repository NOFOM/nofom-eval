# Upstream attribution

NOFOM Eval adapts the sealed-execution worker from the Global Initiative on AI for Health (GI-AI4H) OCI Platform. The source baseline is [FG-AI4H/oci-platform at 740b6eb98967b6babcb3aebe70a2f851911da703](https://github.com/FG-AI4H/oci-platform/tree/740b6eb98967b6babcb3aebe70a2f851911da703). The [BSD 3-Clause license](LICENSE) preserves the upstream copyright and notices.

The upstream record credits **team NOFOM (Dave Ojika, Flapmax)** with reporting containment weaknesses while adapting the Phase 1 reference runner. Upstream incorporated related fixes in PR #515, merged September 9, 2026, at 07:59 UTC as commit `0eec2a65ae7fd1e1240c44f7769e9293d075306b`. The PR clarifies that image pruning already existed on the normal path. The fix extended it to startup failure. [Issue #514](https://github.com/FG-AI4H/oci-platform/issues/514) · [Merged PR #515](https://github.com/FG-AI4H/oci-platform/pull/515)

Flapmax (FLAPMX LLC) is the intended steward for NOFOM Eval. The upstream credit records the technical contribution.

## Ownership and redistribution

The project LICENSE identifies FLAPMX LLC for its original contributions to NOFOM Eval. Redistribution of the inherited OCI Platform code is permitted under the BSD-3-Clause terms in LICENSE. Dependencies carry their respective licenses. The standalone package includes abstract synthetic examples. The canonical clinical schema and PAHO-derived clinical assets remain outside the repository.

The [retinal benchmark](research/idrid/README.md) is a separate research workflow. It retrieves the public IDRiD image subset (CC BY 4.0), a public RetinaEdge-DR model and an ONNX Runtime header at run time. The benchmark documentation credits the sources and links to the license terms. Model weights, retinal images and held-out grades are not bundled.

<!--
SPDX-FileCopyrightText: 2026 Flapmax (FLAPMX LLC)
SPDX-License-Identifier: BSD-3-Clause
-->
