"""Gemeinsame Fixtures: Halle und gespeicherte Messwerte."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import etn_evaluation as ev  # noqa: E402
import etn_kern as k  # noqa: E402


@pytest.fixture(scope="session")
def welt():
    return k.Welt()


@pytest.fixture(scope="session")
def daten():
    return ev.lade_daten()
