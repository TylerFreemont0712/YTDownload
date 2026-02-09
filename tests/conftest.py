"""Shared test configuration and fixtures."""

import os
import sys

import pytest

# Ensure src is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


@pytest.fixture(autouse=True)
def _use_offscreen_platform(monkeypatch):
    """Force Qt to use the offscreen platform for headless testing."""
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
