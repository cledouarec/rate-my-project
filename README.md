# Rate my project

[![Lint](https://github.com/cledouarec/rate-my-project/actions/workflows/lint.yaml/badge.svg)](https://github.com/cledouarec/rate-my-project/actions/workflows/lint.yaml)
[![Unit tests](https://github.com/cledouarec/rate-my-project/actions/workflows/test.yaml/badge.svg)](https://github.com/cledouarec/rate-my-project/actions/workflows/test.yaml)

**Table of Contents**
- [Rate my project](#rate-my-project)
  - [Overview](#overview)
  - [Installation](#installation)
    - [From PyPI (Recommended)](#from-pypi-recommended)
    - [From sources](#from-sources)
  - [Usage](#usage)
    - [Exploration mode](#exploration-mode)
    - [Report mode](#report-mode)
  - [Configuration](#configuration)
    - [Server configuration](#server-configuration)
    - [Metrics configuration](#metrics-configuration)
    - [Fields configuration](#fields-configuration)
    - [Project configuration](#project-configuration)
      - [Report configuration](#report-configuration)
      - [Workflow configuration](#workflow-configuration)
  - [Contribution](#contribution)

## Overview

**rate my project** is a tool designed to help analyze and improve the
efficiency of a project and the team working on it. It does this by integrating
with Jira, a popular project management tool from Atlassian, to retrieve data
and statistics about the project's progress and the team's performance.

![Demo](https://github.com/cledouarec/rate-my-project/raw/main/examples/demo.png)

By collecting this data from Jira, **rate my project** can provide an objective
view of the project's status and help identify areas for improvement. This can
include metrics such as how long tasks take to complete, how many tasks are
being completed on time, and how much work is being done by each team member.

In addition to analyzing the data, **rate my project** also offers the ability
to produce reports in Confluence, another popular collaboration tool in
Atlassian suite. These reports can help visualize the data collected by
**rate my project** and communicate it to stakeholders, team members, and other
interested parties.

Overall, **rate my project** is a useful tool for project managers and team
leaders who want to improve their team's efficiency and effectiveness. By using
data to gain an objective view of the project's progress, they can make
informed decisions and take actions that lead to better outcomes.

In developing this tool, it became clear that defining universal metrics
according to the topology of your JIRA projects was a complex task, so it was
essential to be able to provide a simple way of adding your own metrics in the
form of a plugin.

## Installation

### From PyPI (Recommended)

You can install easily with the following command or insert into your
requirements file :
```shell
pip install rate-my-project
```

### From sources

The project is managed with [uv](https://docs.astral.sh/uv/). To install the
command line from a clone of the repository:
```shell
uv tool install .
```

For the developers, the development tools
([pre-commit](https://pre-commit.com), [pytest](http://docs.pytest.org),
[ruff](https://docs.astral.sh/ruff/) and
[commitizen](https://commitizen-tools.github.io/commitizen/) through
pre-commit) are installed with:
```shell
uv sync
```
The Git hooks can be installed with:
```shell
uv run pre-commit install
```
The hooks can be run manually at any time:
```shell
uv run pre-commit run --all-files
```
See [CONTRIBUTING.md](CONTRIBUTING.md) for the full development set up.

## Usage

The full list of arguments supported can be displayed with the following
helper :
```shell
rate_my_project -h
Usage: rate_my_project [OPTIONS] COMMAND [ARGS]...

  Swiss knife for measuring project efficiency.

Options:
  -v, --verbose  Enables verbose mode.
  -h, --help     Show this message and exit.

Commands:
  explore  Explore efficiency metrics with web interface from CONFIG file.
  report   Generate report from CONFIG file.

```

### Exploration mode

The first command is used to create a dynamic dashboard to explore the metrics.
The dashboard is a simple webapp which let the user entered a JQL query and 
interact with the results.

This mode can be started by executing the following command :
```shell
rate_my_project explore my_config.yaml
```
The dashboard will be accessible at : http://127.0.0.1:8050

### Report mode

The second command is used to create a report on Confluence for every project
in the config file.
The objective of this mode is to automate the reporting after finding the 
right query in exploration mode.

This mode can be started by executing the following command :
```shell
rate_my_project report my_config.yaml
```

The report exports its charts as images with
[Kaleido](https://github.com/plotly/Kaleido), which drives a Chrome or
Chromium browser. If none is installed, download one with:
```shell
plotly_get_chrome
```
or, when the tool is installed with uv:
```shell
uv tool run --from rate-my-project plotly_get_chrome
```

## Configuration

The configuration file support 2 formats :
- [YAML format](https://yaml.org) (Recommended format)
- [JSON format](https://www.json.org)

In the configuration file, there are 4 main sections required :
- `server`
- `metrics`
- `fields`
- `projects`

Some fields could use double quotes to preserve space in their names. The YAML
syntax provides a solution by replacing with simple quote or escaping like
JSON :

**_In Yaml :_**
```yaml
jql: 'project = "MY TEST"'
```
**_In Json :_**
```json
{
  "jql": "project = \"MY TEST\""
}
```

### Server configuration

The `server` node will configure the URL of the Jira and Confluence server.
The credentials could be defined with environment variables or `.env` file.
For the moment, only the username/token authentication is supported.

```
ATLASSIAN_USER=<your login>
ATLASSIAN_TOKEN=<your token>
```

**_In Yaml :_**
```yaml
server:
  jira: "https://my.jira.server.com"
  confluence: "https://my.confluence.server.com"
```
**_In Json :_**
```json
{
  "server": {
    "jira": "https://my.jira.server.com",
    "confluence": "https://my.confluence.server.com"
  }
}
```

| Attribute  | Required | Description                                      |
|------------|:--------:|--------------------------------------------------|
| server     |    ✅     | Main configuration node for server.              |
| jira       |    ✅     | Jira server URL to retrieve tickets information. |
| confluence |    ✅     | Confluence server URL to publish the report.     |

### Metrics configuration

The `metrics` node will define the list of metrics to be used to avoid
unnecessary calculations or analysis.

**_In Yaml :_**
```yaml
metrics:
  - status
```
**_In Json :_**
```json
{
  "metrics": [
    "status"
  ]
}
```

| Attribute    | Required | Description                                            |
|--------------|:--------:|--------------------------------------------------------|
| metrics      |    ✅     | Main configuration node for metrics.                   |
| \<metric\>   |    ✅     | List of metric name. At least one metric is mandatory  |

A metric name is first looked up in the built-in metrics (`status`). If no
built-in metric has this name, it is loaded from a `metrics` package which must
be importable from the Python path, for example by adding its parent directory
to `PYTHONPATH`, or by running `python -m rate_my_project` from this parent
directory. Each metric is a module of this package defining a class which
inherits from `rate_my_project.metric.Metric` and implements
`compute_dashboard` and `compute_report`.

```
metrics/
├── __init__.py
└── my_metric.py
```

```python
from rate_my_project.metric import Metric


class MyMetric(Metric):
    def compute_dashboard(self, data): ...

    def compute_report(self, data): ...
```

```yaml
metrics:
  - status
  - my_metric
```

### Fields configuration

The `fields` node will configure the field name to use since it could be custom
fields.

**_In Yaml :_**
```yaml
fields:
  sprint: "customfield_10001"
  story_points: "customfield_10002"
```
**_In Json :_**
```json
{
  "fields": {
    "sprint": "customfield_10001",
    "story_points": "customfield_10002"
  }
}
```

| Attribute    | Required | Description                                                     |
|--------------|:--------:|-----------------------------------------------------------------|
| fields       |    ✅     | Main configuration node for fields.                             |
| sprint       |    ✅     | Field to store the current sprint.                              |
| story_points |    ✅     | Field to store the estimation in story points of a development. |

### Project configuration

The `projects` node will provide the configuration for each project.

**_In Yaml :_**
```yaml
projects:
  <project name>:
    jql: "project = TEST"
    report:
      space: "SPACE"
      parent_page: "My Parent Page"
    workflow:
      - name: "Backlog"
        status:
          - "Backlog"
      - name: "In progress"
        status:
          - "In progress"
          - "In review"
      - name: "Done"
        status:
          - "Closed"
```
**_In Json :_**
```json
{
  "projects": {
    "<project name>": {
      "jql": "project = TEST",
      "report": {
        "space": "SPACE",
        "parent_page": "My Parent Page"
      },
      "workflow": [
        {
          "name": "Backlog",
          "status": [
            "Backlog"
          ]
        },
        {
          "name": "In progress",
          "status": [
            "In progress",
            "In review"
          ]
        },
        {
          "name": "Done",
          "status": [
            "Closed"
          ]
        }
      ]
    }
  }
}
```

| Attribute        | Required | Description                                                                                                                            |
|------------------|:--------:|----------------------------------------------------------------------------------------------------------------------------------------|
| projects         |    ✅     | Main configuration node for all projects.                                                                                              |
| \<project name\> |    ✅     | Must be replaced by the name of the project.<br/>This name will be used as a title of the report.                                      |
| jql              |    ✅     | [JQL](https://www.atlassian.com/blog/jira-software/jql-the-most-flexible-way-to-search-jira-14) query to retrieve the list of tickets. |
| report           |    ✅     | Configuration node for all attributes related to report generation.                                                                    |
| space            |    ✅     | Confluence destination space.                                                                                                          |
| parent_page      |    ✅     | Confluence parent page of the report page.                                                                                             |
| workflow         |    ✅     | Configuration node for defining workflow.                                                                                              |

#### Report configuration

Specific configuration to publish the report on Confluence.

| Attribute   | Required | Description                                              |
|-------------|:--------:|----------------------------------------------------------|
| space       |    ✅     | Confluence destination space.                            |
| parent_page |    ✅     | Confluence parent page of the report page.               |
| template    |    ❌     | Path to Jinja2 template used to produce the report page. |

#### Workflow configuration

The workflow defines a list of states. Each state permits to map several Jira
state to a "Virtual" state to simplify the metrics charts. 

| Attribute | Required | Description                                                                                                   |
|-----------|:--------:|---------------------------------------------------------------------------------------------------------------|
| name      |    ✅     | Confluence destination space.                                                                                 |
| status    |    ✅     | Confluence parent page of the report page.                                                                    |
| start     |    ❌     | Boolean value to define the current state is considered as the start of the work in order to compute metrics. |
| stop      |    ❌     | Boolean value to define the current state is considered as the stop of the work in order to compute metrics.  |

## Contribution

Unless you explicitly state otherwise, any contribution intentionally submitted
for inclusion in the work by you, shall be as defined in the Apache-2.0 license
without any additional terms or conditions.

See [CONTRIBUTING.md](CONTRIBUTING.md).
