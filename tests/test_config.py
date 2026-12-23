# Copyright 2023-2026 Christophe Le Douarec
"""Unit tests for config."""

from pathlib import Path

import pytest

from rate_my_project.config import GlobalConfig, load_global_config

#: Directory of the example configurations.
EXAMPLES_DIR = Path(__file__).parent.parent / "examples"


@pytest.fixture
def secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set secrets as environment variables.

    Args:
        monkeypatch: Pytest fixture to set the environment variables.
    """
    monkeypatch.setenv("ATLASSIAN_USER", "Username")
    monkeypatch.setenv("ATLASSIAN_TOKEN", "Token")


pytestmark = pytest.mark.usefixtures("secrets")


def test_yaml_basic_config() -> None:
    """YAML basic config must be loaded without errors."""
    config = str(EXAMPLES_DIR / "basic_config.yaml")
    load_global_config(config)


def test_json_basic_config() -> None:
    """JSON basic config must be loaded without errors."""
    config = str(EXAMPLES_DIR / "basic_config.json")
    load_global_config(config)


def test_yaml_multi_projects_config() -> None:
    """YAML multi projects config must be loaded without errors."""
    config = str(EXAMPLES_DIR / "multi_projects_config.yaml")
    load_global_config(config)


def test_json_multi_projects_config() -> None:
    """JSON multi projects config must be loaded without errors."""
    config = str(EXAMPLES_DIR / "multi_projects_config.json")
    load_global_config(config)


def test_yaml_multi_projects_with_anchor_config() -> None:
    """YAML multi projects config with_anchor must be loaded without errors."""
    config = str(EXAMPLES_DIR / "multi_projects_with_anchor_config.yaml")
    load_global_config(config)


def test_config_with_empty_config() -> None:
    """An empty config must raise an error."""
    with pytest.raises(TypeError, match="config"):
        GlobalConfig({})
