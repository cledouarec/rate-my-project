# Copyright 2023-2026 Christophe Le Douarec
"""Unit tests for jiraclient."""

import pytest

from rate_my_project.connectors import JiraClient


def test_create_jira_client_with_empty_url() -> None:
    """Jira client creation with invalid url must raise an error."""
    with pytest.raises(ValueError, match="Jira URL is invalid"):
        JiraClient("", "user", "pass")


def test_create_jira_client_with_empty_authentication() -> None:
    """Jira client creation with invalid username must raise an error."""
    with pytest.raises(ValueError, match="Jira username is invalid"):
        JiraClient("http://test", "", "pass")


def test_create_jira_client_with_empty_password() -> None:
    """Jira client creation with invalid password must raise an error."""
    with pytest.raises(ValueError, match="Jira password is invalid"):
        JiraClient("http://test", "user", "")
