"""Level loading utilities."""

from __future__ import annotations

import json
from pathlib import Path

from .config import DATA_DIR, CURRICULA_GENERATED_DIR
from .models import Level


def _load_json_levels(path: Path) -> list[Level]:
    """Load levels from a JSON file."""
    if not path.exists():
        return []
    with open(path) as f:
        data = json.load(f)
    return [Level(**lv) for lv in data]


def load_seed_levels() -> list[Level]:
    return _load_json_levels(DATA_DIR / "seed_levels.json")


def load_heldout_levels() -> list[Level]:
    return _load_json_levels(DATA_DIR / "heldout_levels.json")


def load_adversarial_levels() -> list[Level]:
    return _load_json_levels(DATA_DIR / "adversarial_levels.json")


def load_practice_levels() -> list[Level]:
    """Load all generated practice/curriculum levels."""
    levels: list[Level] = []
    if not CURRICULA_GENERATED_DIR.exists():
        return levels
    for f in sorted(CURRICULA_GENERATED_DIR.glob("*.json")):
        with open(f) as fh:
            data = json.load(fh)
        # Each curriculum JSON may contain a list of worlds with embedded levels
        if isinstance(data, dict) and "worlds" in data:
            for w in data["worlds"]:
                if "level" in w and w["level"] is not None:
                    lv = Level(**w["level"])
                    lv.split = "practice"
                    levels.append(lv)
        elif isinstance(data, list):
            for item in data:
                lv = Level(**item)
                lv.split = "practice"
                levels.append(lv)
    return levels


def load_all_levels() -> dict[str, list[Level]]:
    """Return all levels grouped by split."""
    return {
        "train": load_seed_levels(),
        "heldout": load_heldout_levels(),
        "adversarial": load_adversarial_levels(),
        "practice": load_practice_levels(),
    }


def get_level_by_id(level_id: str) -> Level | None:
    """Find a level by ID across all splits."""
    for levels in load_all_levels().values():
        for lv in levels:
            if lv.id == level_id:
                return lv
    return None
