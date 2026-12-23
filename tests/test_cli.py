# Copyright 2026 Christophe Le Douarec
"""Tests for the command line interface."""

from click.testing import CliRunner

from rate_my_project.cli import cli


def test_help_succeeds() -> None:
    """The ``--help`` option lists the commands and exits successfully."""
    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "explore" in result.output
    assert "report" in result.output


def test_report_requires_an_existing_config() -> None:
    """The ``report`` command rejects a missing configuration file."""
    result = CliRunner().invoke(cli, ["report", "missing.yaml"])
    assert result.exit_code != 0
    assert "does not exist" in result.output
