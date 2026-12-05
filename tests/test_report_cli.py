# SPDX-FileCopyrightText: 2026 Flapmax (FLAPMX LLC)
# SPDX-License-Identifier: BSD-3-Clause
"""Exercise the standalone scoring entry point with real files."""

import json

from nofom_eval.cli import main


def test_scoring_reports_only_aggregates_and_never_overwrites(tmp_path):
    (tmp_path / "index.json").write_text('{"numClasses":2,"items":["one","two","three"]}')
    labels = tmp_path / "labels.json"
    labels.write_text('{"predictions":{"one":0,"two":0,"three":1}}')
    predictions = tmp_path / "predictions.json"
    predictions.write_text('{"predictions":{"one":0,"two":1}}')
    report = tmp_path / "report.json"
    args = [
        "score",
        "--task",
        str(tmp_path),
        "--labels",
        str(labels),
        "--predictions",
        str(predictions),
        "--result",
        str(report),
    ]
    assert main(args) == 0
    first_report = report.read_text()
    assert json.loads(first_report) == {
        "schemaVersion": 1,
        "status": "COMPLETED",
        "items": 3,
        "predicted": 2,
        "correct": 1,
        "coverage": 2 / 3,
        "accuracy": 1 / 3,
        "accuracyOnPredictions": 0.5,
    }
    assert main(args) == 2
    assert report.read_text() == first_report


def test_scoring_refuses_incomplete_reference(tmp_path):
    (tmp_path / "index.json").write_text('{"numClasses":2,"items":["one","two"]}')
    labels = tmp_path / "labels.json"
    labels.write_text('{"predictions":{"one":0}}')
    report = tmp_path / "report.json"
    assert (
        main(
            [
                "score",
                "--task",
                str(tmp_path),
                "--labels",
                str(labels),
                "--predictions",
                str(labels),
                "--result",
                str(report),
            ]
        )
        == 2
    )
    assert not report.exists()
