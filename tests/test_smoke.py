"""Smoke tests for the project foundation."""

import sys
from importlib.metadata import version

import demand_forecasting


def test_python_version_matches_pin() -> None:
    assert sys.version_info[:3] == (3, 15, 3)


def test_package_metadata_is_importable() -> None:
    assert demand_forecasting.__version__ == version("intelligent-demand-forecasting")
