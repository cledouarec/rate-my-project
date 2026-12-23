# Copyright 2026 Christophe Le Douarec
"""Tests for the status metric."""

from pathlib import Path

import pytest

from rate_my_project.metric import Metric, MetricData
from rate_my_project.metrics.status import Status

#: Workflow of the test project.
WORKFLOW = [
    {"name": "Backlog", "status": ["Open"]},
    {"name": "In Progress", "status": ["In Progress"]},
    {"name": "Done", "status": ["Done", "Closed"]},
]


def _ticket(key: str, issue_type: str, created: str) -> dict:
    """Build a Jira ticket as returned by the REST API.

    Args:
        key: Key of the ticket.
        issue_type: Name of the issue type.
        created: Creation date in ISO format.

    Returns:
        Ticket information.
    """
    return {
        "key": key,
        "fields": {
            "sprint": None,
            "story_points": 3,
            "fixVersions": [{"name": "1.0"}],
            "issuetype": {"name": issue_type},
            "summary": f"Summary of {key}",
            "reporter": {"displayName": "Reporter"},
            "created": created,
        },
    }


@pytest.fixture
def metric_data() -> MetricData:
    """Create metric data with one bug and one story.

    Returns:
        Data for metric.
    """
    tickets = [
        _ticket("PRJ-1", "Bug", "2024-01-01T10:00:00.000+0000"),
        _ticket("PRJ-2", "Story", "2024-01-02T10:00:00.000+0100"),
    ]
    changelogs = [
        [
            {
                "created": "2024-01-03T10:00:00.000+0000",
                "items": [
                    {"fieldId": "status", "toString": "In Progress"},
                    {"fieldId": "assignee", "toString": "Developer"},
                ],
            },
        ],
        [],
    ]
    return MetricData.from_tickets_and_changelogs(
        {"sprint": "sprint", "story_points": "story_points"},
        WORKFLOW,
        tickets,
        changelogs,
        [],
    )


def test_metric_data_maps_status_to_workflow(metric_data: MetricData) -> None:
    """The changelogs are mapped to the workflow states."""
    last_status = metric_data.changes.groupby("key")["status"].last()
    assert last_status.to_dict() == {
        "PRJ-1": "In Progress",
        "PRJ-2": "Backlog",
    }


def test_status_report_writes_figures(
    metric_data: MetricData,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """The report renders one PNG figure per issue type with kaleido."""
    monkeypatch.setattr(Metric, "OUTPUT_DIR", str(tmp_path))

    report = Status().compute_report(metric_data)

    assert report.metric_name == "Status"
    assert report.figures == [
        f"{tmp_path}/bug.png",
        f"{tmp_path}/story.png",
    ]
    for figure in report.figures:
        assert Path(figure).read_bytes().startswith(b"\x89PNG")


def test_status_dashboard_has_one_row(metric_data: MetricData) -> None:
    """The dashboard groups the figures of all issue types in one row."""
    assert len(Status().compute_dashboard(metric_data)) == 1
