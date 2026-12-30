"""Gemeinsame Fixtures: die Mini-Instanz von Hand (zwei Linien, Gewinne 4 und 2, Strafe 2, Folgeschaden 0,5, ein Team)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))


@pytest.fixture
def mini():
    """(g, s, theta)."""
    return [4, 2], 2, 0.5
