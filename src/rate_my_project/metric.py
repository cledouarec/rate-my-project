# Copyright 2023-2026 Christophe Le Douarec
"""Common metric interface."""

from __future__ import annotations

import importlib
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import dash_bootstrap_components as dbc
import pandas as pd
from dash import dcc
from dateutil.parser import isoparse

if TYPE_CHECKING:
    import plotly.graph_objects as go

#: Create logger for this file.
logger = logging.getLogger()


@dataclass
class MetricData:
    """Tickets information used to produce metrics and analysis."""

    #: Raw data in case of advanced or custom processing needed
    raw: tuple

    #: Basics information like title, reporter, type, nb sprint, etc
    info: pd.DataFrame

    #: Information which change during time like status, assignee, etc
    changes: pd.DataFrame

    #: Workflow of the project
    workflow: list

    @classmethod
    def from_tickets_and_changelogs(
        cls,
        fields: dict,
        workflow: list,
        tickets: list,
        tickets_changelogs: list,
        tickets_parents: list,
    ) -> MetricData:
        """Create data for metric from `tickets` and `changelogs` information.

        Args:
            fields: Dictionary of fields to retrieve.
            workflow: List of state in the workflow.
            tickets: List of tickets information.
            tickets_changelogs: List of changelogs associated to tickets.
            tickets_parents: List of parent tickets associated to tickets.

        Returns:
            Data for metric.
        """
        logger.debug("Create data for metric from tickets and changelogs")

        raw = (fields, workflow, tickets, tickets_changelogs, tickets_parents)

        tickets_info = []
        tickets_changes = []
        status_backlog = cls._map_status_from_workflow("Backlog", workflow)

        for ticket, changelogs in zip(
            tickets,
            tickets_changelogs,
            strict=False,
        ):
            key = ticket["key"]
            tickets_info.append(cls._ticket_info(fields, ticket))
            assignee = "Unassigned"
            status = status_backlog
            tickets_changes.append(
                {
                    "key": key,
                    "date": isoparse(ticket["fields"]["created"]),
                    "assignee": assignee,
                    "status": status,
                },
            )

            for changelog in changelogs:
                for change in changelog["items"]:
                    change_type = change.get("fieldId")
                    if not change_type:
                        continue
                    if change_type == "assignee":
                        if change["toString"]:
                            assignee = change["toString"]
                        else:
                            assignee = "Unassigned"
                    elif change_type == "status":
                        status = cls._map_status_from_workflow(
                            change["toString"],
                            workflow,
                        )
                    else:
                        continue

                    tickets_changes.append(
                        {
                            "key": key,
                            "date": isoparse(changelog["created"]),
                            "assignee": assignee,
                            "status": status,
                        },
                    )

        tickets_info_df = pd.DataFrame.from_records(tickets_info, index="key")
        tickets_changes_df = pd.DataFrame.from_records(tickets_changes)
        tickets_changes_df["date"] = pd.to_datetime(
            tickets_changes_df["date"],
            utc=True,
        )
        status_order = pd.CategoricalDtype(
            categories=[state["name"] for state in workflow],
            ordered=True,
        )
        tickets_changes_df["status"] = tickets_changes_df["status"].astype(
            status_order,
        )

        logger.debug("Data for metric created")
        return cls(raw, tickets_info_df, tickets_changes_df, workflow)

    @staticmethod
    def _ticket_info(fields: dict, ticket: dict) -> dict:
        """Extract the basic information of a `ticket`.

        Args:
            fields: Dictionary of fields to retrieve.
            ticket: Ticket information.

        Returns:
            Basic information of the ticket.
        """
        sprints = ticket["fields"].get(fields["sprint"])
        if not sprints:
            sprints = []

        fix_versions = [
            fix_version["name"]
            for fix_version in ticket["fields"]["fixVersions"]
        ]

        parent = None
        if ticket["fields"].get("parent"):
            parent = ticket["fields"]["parent"]["key"]

        return {
            "key": ticket["key"],
            "type": ticket["fields"]["issuetype"]["name"],
            "summary": ticket["fields"]["summary"],
            "reporter": ticket["fields"]["reporter"]["displayName"],
            "story point": ticket["fields"].get(fields["story_points"]),
            "sprints": len(sprints),
            "versions": fix_versions,
            "parent": parent,
        }

    @staticmethod
    def _map_status_from_workflow(status: str, workflow: list) -> str:
        """Map the `status` to the name of its state in the `workflow`.

        If the `status` is not associated to a state, it returns the given
        `status` in input.

        Args:
            status: Status to map.
            workflow: List of state in the workflow.

        Returns:
            Status name.
        """
        for state in workflow:
            if status in state["status"]:
                return state["name"]
        return status


@dataclass
class MetricReport:
    """Information used to produce the report of a metric."""

    #: Name of the metric. Used to retrieve template associated.
    metric_name: str

    #: List of the figures to include in the report.
    figures: list[str]

    #: Additional data used to generate report.
    report_data: dict | None = None


class Metric(ABC):
    """This class is used to provide an interface for all metrics."""

    #: Define output directory.
    OUTPUT_DIR: str = "out"

    @abstractmethod
    def compute_dashboard(self, data: MetricData) -> list[dbc.Row]:
        """Interface to compute widget of the dashboard related to this metric.

        Args:
            data: Metric input data.

        Returns:
            Dash widgets.
        """

    @abstractmethod
    def compute_report(self, data: MetricData) -> MetricReport:
        """Interface to compute widget of the report related to this metric.

        Args:
            data: Metric input data.

        Returns:
            Report of the metric.
        """

    @staticmethod
    def _draw_figure(title: str, figure: go.Figure) -> dbc.Col:
        """Helper function to set a graph in a common layout.

        Args:
            title: Title of the graph.
            figure: Graph.

        Returns:
            Dash widgets.
        """
        figure.update_traces(
            hoverinfo="label+percent",
            textinfo="value+percent",
        )
        return dbc.Col(
            dbc.Card(
                [
                    dbc.CardHeader(title),
                    dbc.CardBody(
                        dcc.Graph(
                            figure=figure,
                            config={
                                "displaylogo": False,
                            },
                        ),
                    ),
                ],
            ),
            md=12,
            lg=6,
        )


class Metrics:
    """This class is used to manipulate all metrics registered."""

    def __init__(self, metrics: list[str]) -> None:
        """Constructs the list of metric from the `metrics` list.

        Args:
            metrics: List of metrics name.
        """
        self._metrics = Metrics._load_metrics(metrics)

        # Create output directory
        output_dir = Path(Metric.OUTPUT_DIR)
        if not output_dir.exists():
            output_dir.mkdir()

    @staticmethod
    def _load_metrics(metrics: list[str]) -> list[Metric]:
        """Load all metrics as plugins.

        By default, if no metrics is given, a default empty metric is loaded.

        Args:
            metrics: List of metrics name to load.

        Returns:
            Metrics classes loaded.
        """
        loaded_classes = []
        for metric in metrics:
            try:
                loaded_class = Metrics._load_metric(metric)
            except (ImportError, AttributeError):
                logger.exception("Error loading metric class %s", metric)
                continue
            if loaded_class is not None:
                loaded_classes.append(loaded_class)
        return loaded_classes

    @staticmethod
    def _load_metric(metric: str) -> Metric | None:
        """Load one metric as plugin.

        The metric is looked up in the built-in metrics first, then in a
        user-provided `metrics` package importable from `sys.path`.

        Args:
            metric: Name of the metric to load.

        Returns:
            Metric loaded, or None if the module has no metric class.

        Raises:
            ModuleNotFoundError: If the metric module or one of its
                dependencies cannot be found.
        """
        builtin_name = f"{__package__}.metrics.{metric}"
        try:
            metric_module = importlib.import_module(builtin_name)
        except ModuleNotFoundError as error:
            if error.name != builtin_name:
                raise
            metric_module = importlib.import_module(f"metrics.{metric}")
        metric_class = None
        for obj in metric_module.__dict__.values():
            if isinstance(obj, type) and Metric in obj.__bases__:
                metric_class = obj
                break
        if metric_class:
            logger.debug("Loaded metric class: %s", metric)
            return metric_class()
        logger.error(
            "No class inheriting from Metric found in metrics module %s",
            metric,
        )
        return None

    def compute_dashboard(self, data: MetricData) -> list[dbc.Row]:
        """Compute widgets of the dashboard related to all metrics.

        Args:
            data: Metric input data.

        Returns:
            Dash widgets.
        """
        metrics_dashboard: list = []
        for metric in self._metrics:
            metrics_dashboard.extend(metric.compute_dashboard(data))
        return metrics_dashboard

    def compute_report(self, data: MetricData) -> list[MetricReport]:
        """Compute report related to all metrics.

        Args:
            data: Metric input data.

        Returns:
            Report of all metrics.
        """
        return [metric.compute_report(data) for metric in self._metrics]
