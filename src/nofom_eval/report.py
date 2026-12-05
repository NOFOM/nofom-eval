# SPDX-FileCopyrightText: 2026 Flapmax (FLAPMX LLC)
# SPDX-License-Identifier: BSD-3-Clause
"""Aggregate scoring and private report export."""

import json
import os
import tempfile
from pathlib import Path

from .inputs import InputIndex
from .predictions import parse_predictions

MAX_JSON_BYTES = 64 * 1024 * 1024


def read_bounded(path: Path, limit: int = MAX_JSON_BYTES) -> bytes:
    with path.open("rb") as stream:
        content = stream.read(limit + 1)
    if len(content) > limit:
        raise ValueError("JSON input exceeds its size limit")
    return content


def load_classes(path: Path, index: InputIndex) -> dict[str, int]:
    return parse_predictions(read_bounded(path).decode("utf-8"), index)


def load_reference(path: Path, index: InputIndex) -> dict[str, int]:
    if index.num_classes is None or not 0 < index.item_count <= 100_000:
        raise ValueError("Scoring requires numClasses and 1 to 100000 indexed items")
    labels = load_classes(path, index)
    if labels.keys() != index.item_ids:
        raise ValueError("Reference labels must cover the entire index")
    return labels


def aggregate(labels: dict[str, int], predictions: dict[str, int]) -> dict:
    total = len(labels)
    predicted = len(predictions)
    correct = sum(labels[item] == value for item, value in predictions.items())
    return {
        "schemaVersion": 1,
        "status": "COMPLETED",
        "items": total,
        "predicted": predicted,
        "correct": correct,
        "coverage": predicted / total,
        "accuracy": correct / total,
        "accuracyOnPredictions": correct / predicted if predicted else None,
    }


def write_report(path: Path, report: dict) -> None:
    # Publish a fully written private file atomically without replacing a report.
    with tempfile.NamedTemporaryFile(
        dir=path.parent, mode="w", encoding="utf-8", delete=False
    ) as stream:
        private_path = Path(stream.name)
        try:
            json.dump(report, stream, allow_nan=False, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
            os.link(private_path, path)
        finally:
            private_path.unlink()
