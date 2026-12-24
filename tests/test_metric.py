# Copyright 2026 Christophe Le Douarec
"""Tests for the metrics loader."""

import sys
import textwrap
from pathlib import Path

import pandas as pd
import pytest

from rate_my_project import metrics as builtin_metrics
from rate_my_project.metric import MetricData, Metrics
from rate_my_project.metrics.status import Status

#: Data given to the metrics, its content is not used by these tests.
EMPTY_DATA = MetricData(
    raw=(),
    info=pd.DataFrame(),
    changes=pd.DataFrame(),
    workflow=[],
)


@pytest.fixture
def isolated_metrics(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run in an empty directory, without any user `metrics` package loaded.

    Args:
        tmp_path: Pytest fixture providing an empty directory.
        monkeypatch: Pytest fixture to restore the state afterwards.
    """
    monkeypatch.chdir(tmp_path)
    for name in list(sys.modules):
        if name == "metrics" or name.startswith("metrics."):
            monkeypatch.delitem(sys.modules, name)


def _logged_errors(caplog: pytest.LogCaptureFixture) -> list[BaseException]:
    """Return the exceptions logged while loading the metrics.

    Args:
        caplog: Pytest fixture capturing the logs.

    Returns:
        Logged exceptions.
    """
    return [
        record.exc_info[1]
        for record in caplog.records
        if record.exc_info and record.exc_info[1]
    ]


@pytest.mark.usefixtures("isolated_metrics")
def test_load_builtin_metric_outside_repository(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A built-in metric is loaded without a `metrics` package in sys.path."""
    monkeypatch.setattr(Status, "compute_dashboard", lambda _, __: ["status"])

    metrics = Metrics(["status"])

    assert _logged_errors(caplog) == []
    assert metrics.compute_dashboard(EMPTY_DATA) == ["status"]


@pytest.mark.usefixtures("isolated_metrics")
def test_load_user_metric_from_metrics_package(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A metric missing from the built-in ones is loaded from `metrics`."""
    package = tmp_path / "user" / "metrics"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (package / "custom.py").write_text(
        textwrap.dedent(
            """
            from rate_my_project.metric import Metric


            class Custom(Metric):
                def compute_dashboard(self, data):
                    return ["custom"]

                def compute_report(self, data):
                    return None
            """,
        ),
    )
    monkeypatch.syspath_prepend(tmp_path / "user")

    metrics = Metrics(["custom"])

    assert metrics.compute_dashboard(EMPTY_DATA) == ["custom"]


@pytest.mark.usefixtures("isolated_metrics")
def test_load_broken_builtin_metric_reports_its_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A built-in metric failing to import is not hidden by the fallback."""
    (tmp_path / "broken.py").write_text("import missing_dependency\n")
    monkeypatch.setattr(
        builtin_metrics,
        "__path__",
        [*builtin_metrics.__path__, str(tmp_path)],
    )
    monkeypatch.delitem(
        sys.modules,
        "rate_my_project.metrics.broken",
        raising=False,
    )

    metrics = Metrics(["broken"])

    assert metrics.compute_dashboard(EMPTY_DATA) == []
    errors = _logged_errors(caplog)
    assert len(errors) == 1
    assert isinstance(errors[0], ModuleNotFoundError)
    assert errors[0].name == "missing_dependency"


@pytest.mark.usefixtures("isolated_metrics")
def test_load_unknown_metric_is_skipped(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An unknown metric is reported and skipped."""
    metrics = Metrics(["unknown"])

    assert metrics.compute_dashboard(EMPTY_DATA) == []
    errors = _logged_errors(caplog)
    assert len(errors) == 1
    assert isinstance(errors[0], ModuleNotFoundError)
