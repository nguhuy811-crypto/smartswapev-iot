"""Unified report content facade for SmartSwapEV-CSharp HUST KTPMUD report."""

from __future__ import annotations

from content_part1 import META, CH1, CH2, CH3_INTRO
from content_usecases import USE_CASES
from content_db import CH4_INTRO, RELATIONAL_GRID_CELLS, THREE_NF_TABLES, DATA_DICTIONARY
from content_ch5_ch6 import CH5, CH6, MERMAID_BLOCKS

__all__ = [
    "META",
    "CH1",
    "CH2",
    "CH3_INTRO",
    "USE_CASES",
    "CH4_INTRO",
    "RELATIONAL_GRID_CELLS",
    "THREE_NF_TABLES",
    "DATA_DICTIONARY",
    "CH5",
    "CH6",
    "MERMAID_BLOCKS",
]
