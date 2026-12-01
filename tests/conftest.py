"""Shared pytest setup for the npt tests."""
import os

import pytest


@pytest.fixture(autouse=True)
def isolated_git_config(monkeypatch):
    """Ignore the developer's global and system git config in every test and subprocess."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
