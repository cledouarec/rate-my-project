# Copyright 2023-2026 Christophe Le Douarec
"""Unit tests for confluenceclient."""

import pytest

from rate_my_project.connectors import ConfluenceClient


def test_create_confluence_client_with_empty_url() -> None:
    """Confluence client creation with invalid url must raise an error."""
    with pytest.raises(ValueError, match="Confluence URL is invalid"):
        ConfluenceClient("", "user", "pass")


def test_create_confluence_client_with_empty_username() -> None:
    """Confluence client creation with invalid username must fail."""
    with pytest.raises(ValueError, match="Confluence username is invalid"):
        ConfluenceClient("http://test", "", "pass")


def test_create_confluence_client_with_empty_password() -> None:
    """Confluence client creation with invalid password must fail."""
    with pytest.raises(ValueError, match="Confluence password is invalid"):
        ConfluenceClient("http://test", "user", "")
