"""Gemeinsame Fixtures: die Mini-Instanz, an der jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))


@pytest.fixture
def h1():
    """Das Handbeispiel: 11 Stellen. Tiefen 0 1 1 1 2 2 2 3 3 3 4; Euler-Tour 0 1 4 7 4 1 5 1 0 2 0 3 6 8 10 8 6 9 6 3 0 (von Hand aufgeschrieben)."""
    return [-1, 0, 0, 0, 1, 1, 3, 4, 6, 6, 8]
