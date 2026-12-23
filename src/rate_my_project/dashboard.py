# Copyright 2023-2026 Christophe Le Douarec
"""Web dashboard to explore metrics."""

import asyncio

import dash_bootstrap_components as dbc
import diskcache
from dash import Dash, DiskcacheManager, Input, Output, State, dcc, html
from dash.exceptions import PreventUpdate
from dash_bootstrap_templates import load_figure_template

from .config import GlobalConfig
from .metric import MetricData, Metrics
from .utils import fetch_tickets_information

# local cache to store query results
cache = diskcache.FanoutCache()
# Jira client to do the requests
CONFIG: GlobalConfig


def create_application_layout() -> html.Div:
    """Create layout of dashboard application dashboard.

    Returns:
        Layout of the dashboard.
    """
    navbar = dbc.NavbarSimple(
        children=[],
        brand="Rate My Project",
        brand_href="#",
        color="primary",
        dark=True,
        className="mb-3",
    )

    search = dbc.Container(
        [
            dbc.Row(
                [
                    dbc.Col(
                        [
                            dbc.Input(
                                id="jql_input",
                                type="text",
                                placeholder="Enter your JQL query here",
                            ),
                            dbc.FormFeedback(
                                "Valid JQL query",
                                id="jql_ok",
                                type="valid",
                            ),
                            dbc.FormFeedback(
                                "",
                                id="jql_error",
                                type="invalid",
                            ),
                        ],
                    ),
                    dbc.Col(
                        dbc.Button("Run Analysis", id="run_button"),
                        width="auto",
                    ),
                ],
            ),
        ],
        className="mb-3",
    )

    return html.Div(
        [
            # List of tickets retrieved with last JQL query.
            dcc.Store(id="tickets", storage_type="session"),
            navbar,
            search,
            dbc.Container(id="metrics"),
        ],
    )


def create_application() -> Dash:
    """Create dashboard application and define the layout of the dashboard.

    Returns:
        Dashboard application.
    """
    app = Dash(
        external_stylesheets=[dbc.themes.COSMO],
        background_callback_manager=DiskcacheManager(cache, expire=60),
    )
    load_figure_template("cosmo")
    app.layout = create_application_layout()
    return app


application = create_application()


@cache.memoize(typed=True, expire=60)
def fetch_data_for_metric_from_jql(jql: str) -> MetricData:
    """Fetch the tickets from `JQL` query and create data used by metric.

    The data is cached during 60s to avoid too many requests to the server.

    Args:
        jql: JQL query.

    Returns:
        Data for metric.
    """
    jira_information = asyncio.run(
        fetch_tickets_information(CONFIG.jira_client(), jql),
    )
    return MetricData.from_tickets_and_changelogs(
        CONFIG.config.fields.dict(),
        CONFIG.config.projects[0].workflow_to_dict(),
        *jira_information,
    )


@application.callback(
    inputs=Input("jql_input", "n_submit"),
    state=State("run_button", "n_clicks"),
    output=Output("run_button", "n_clicks"),
)
def on_jql_input_entered(
    jql: int | None,
    run_button_clicks: int | None,
) -> int:
    """Run the analysis when the JQL is validated with enter.

    It simulates a click on the run button.

    Args:
        jql: Number of times enter was pressed in the JQL input.
        run_button_clicks: Number of clicks on the run button.

    Returns:
        New number of clicks on the run button.

    Raises:
        PreventUpdate: If enter was never pressed.
    """
    if not jql:
        raise PreventUpdate

    if run_button_clicks:
        return run_button_clicks + 1
    return 1


@application.callback(
    inputs=Input("run_button", "n_clicks"),
    state=State("jql_input", "value"),
    output=Output("metrics", "children"),
    background=True,
    running=[
        (Output("run_button", "disabled"), True, False),
    ],
)
def on_run_button_clicked(_: int | None, jql: str | None) -> list[dbc.Row]:
    """Execute the analysis when the run button is clicked.

    The tickets are fetched from the JQL query.

    Args:
        _: Number of clicks on the run button.
        jql: JQL query.

    Returns:
        Dash widgets of all metrics.

    Raises:
        PreventUpdate: If the JQL query is empty.
    """
    if not jql:
        raise PreventUpdate
    metrics = Metrics(CONFIG.config.metrics)
    tickets = fetch_data_for_metric_from_jql(jql)
    return metrics.compute_dashboard(tickets)


@application.callback(
    inputs=Input("jql_input", "value"),
    output=[
        Output("jql_input", "valid"),
        Output("jql_input", "invalid"),
        Output("jql_error", "children"),
    ],
)
def on_jql_input_updated(jql: str | None) -> tuple[bool, bool, str]:
    """Validate the JQL query syntax.

    Args:
        jql: JQL query.

    Returns:
        Whether the query is valid, invalid, and the error message.
    """
    if not jql:
        return False, False, ""
    try:
        asyncio.run(CONFIG.jira_client().validate_jql(jql))
    except Exception as error:  # ruff: ignore[catch-exception-or-base-exception]
        # Any failure is reported to the user next to the input.
        return False, True, str(error)
    else:
        return True, False, ""


def start_web_application(global_config: GlobalConfig) -> None:
    """Start dashboard server.

    Args:
        global_config: Global configuration.
    """
    # The Dash callbacks are module-level functions reading this configuration.
    global CONFIG  # ruff: ignore[global-statement]
    CONFIG = global_config
    application.run_server(debug=False)
