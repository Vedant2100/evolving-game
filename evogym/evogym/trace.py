"""Trace recording and serialization."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from .config import RUNS_DIR
from .models import Trace


def make_run_id(agent_name: str) -> str:
    return f"{agent_name}_{uuid.uuid4().hex[:8]}"


def save_trace(trace: Trace, directory: Path | None = None) -> Path:
    """Save a single trace to JSON."""
    d = directory or RUNS_DIR
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"trace_{trace.run_id}.json"
    with open(path, "w") as f:
        json.dump(trace.model_dump(), f, indent=2)
    return path


def save_traces(traces: list[Trace], filename: str = "baseline.json", directory: Path | None = None) -> Path:
    """Save multiple traces to a single JSON file."""
    d = directory or RUNS_DIR
    d.mkdir(parents=True, exist_ok=True)
    path = d / filename
    with open(path, "w") as f:
        json.dump([t.model_dump() for t in traces], f, indent=2)
    return path


def load_traces(filename: str = "baseline.json", directory: Path | None = None) -> list[Trace]:
    """Load traces from a JSON file."""
    d = directory or RUNS_DIR
    path = d / filename
    if not path.exists():
        return []
    with open(path) as f:
        data = json.load(f)
    return [Trace(**t) for t in data]
