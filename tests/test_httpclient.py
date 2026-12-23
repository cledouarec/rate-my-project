# Copyright 2023-2026 Christophe Le Douarec
"""Unit tests for httpclient."""

import pytest
from aiohttp import BasicAuth

from rate_my_project.connectors import HttpClient


def test_create_http_client_with_empty_url() -> None:
    """Http client creation with invalid url must raise an error."""
    with pytest.raises(ValueError, match="Http URL is invalid"):
        HttpClient("", BasicAuth("user", "pass"))


def test_create_jira_client_with_empty_username() -> None:
    """Http client creation with no authentication must succeed."""
    HttpClient("http://test", None)
