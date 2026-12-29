"""Shared I/O for FOR-instance: find the data, read the split, read LAS files.

Copied from the rail project (src/pointio.py) and adapted: LAS only, the split
comes from a CSV instead of folders, and test files are guarded.
Files are only read, never modified.
"""

from __future__ import annotations

import os
from pathlib import Path

import laspy
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_ROOT / "results"
# final_test.py sets this variable, so that test arrays never mix with dev arrays.
PROCESSED_DIR = PROJECT_ROOT / "data" / os.environ.get("FOREST_PROCESSED", "processed")

COLLECTIONS = {"NIBIO": "Norway", "CULS": "Czech Republic", "TUWIEN": "Austria",
               "RMIT": "Australia", "SCION": "New Zealand"}

# From readMe.txt in the dataset.
CLASSES = {0: "Unclassified", 1: "Low vegetation", 2: "Terrain", 3: "Out-points",
           4: "Stem", 5: "Live branches", 6: "Woody branches"}
TREE_CLASSES = (4, 5, 6)


def find_data_dir() -> Path:
    """$FORINSTANCE_DIR, else the unzipped download, else a copy in the project root."""
    env = os.environ.get("FORINSTANCE_DIR")
    candidates = [Path(env)] if env else []
    candidates += [PROJECT_ROOT / "data" / "raw" / "FORinstance_dataset",
                   PROJECT_ROOT / "FORinstance_dataset"]
    for c in candidates:
        if (c / "data_split_metadata.csv").is_file():
            return c
    raise FileNotFoundError(f"data_split_metadata.csv not found in any of: {candidates}")


def read_split(data_dir: Path) -> pd.DataFrame:
    """Official split: columns path, folder, split ('dev'/'test'), exists."""
    df = pd.read_csv(data_dir / "data_split_metadata.csv")
    df["exists"] = [(data_dir / p).is_file() for p in df["path"]]
    return df


def read_header(path: Path) -> laspy.LasHeader:
    """Header only (counts, bounding box, fields). Safe for test files."""
    with laspy.open(path) as f:
        return f.header


def load_points(data_dir: Path, rel_path: str, allow_test: bool = False) -> laspy.LasData:
    """Read all points of one file. Refuses test files unless allow_test=True.

    Only the single final evaluation should pass allow_test=True.
    """
    split = read_split(data_dir).set_index("path")["split"]
    if rel_path not in split.index:
        raise KeyError(f"{rel_path} is not in the official split file")
    if split[rel_path] != "dev" and not allow_test:
        raise PermissionError(f"{rel_path} is a TEST file; keep it untouched until the final run")
    return laspy.read(data_dir / rel_path)


def read_tree_table(data_dir: Path, collection: str) -> pd.DataFrame:
    """Field-measured trees: plotID (absent for RMIT), treeID, DBH in cm."""
    # utf-8-sig: two of the files start with an invisible byte-order mark.
    return pd.read_csv(data_dir / collection / f"tree_data_{collection}.csv", encoding="utf-8-sig")
