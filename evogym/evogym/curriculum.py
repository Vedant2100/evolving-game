"""Curriculum generation — create practice levels from failure diagnoses."""

from __future__ import annotations

import json
from pathlib import Path

from .config import CURRICULA_GENERATED_DIR
from .models import Diagnosis, Curriculum, CurriculumWorld, Level


# ── Practice level templates per failure mode ────────────────────────────

def _key_door_curriculum(diag: Diagnosis) -> Curriculum:
    return Curriculum(
        id="key_door_curriculum",
        source_failure_mode="missing_key_door_reasoning",
        target_skill="key_door_skill.md",
        worlds=[
            CurriculumWorld(
                id="key_door_easy",
                difficulty="easy",
                description="Key is adjacent to the locked door.",
                teaches=["pickup_matching_key", "unlock_matching_door"],
                level=Level(
                    id="key_door_easy", name="Key Adjacent to Door", split="practice",
                    width=6, height=6, start=[0, 0], goal=[5, 5],
                    walls=[[3, 0], [3, 1], [3, 2], [3, 3]],
                    keys=[{"color": "red", "pos": [2, 4]}],
                    doors=[{"color": "red", "pos": [3, 4], "locked": True}],
                    traps=[], switches=[], max_steps=25, target_skill="key_door_reasoning",
                ),
            ),
            CurriculumWorld(
                id="key_door_medium",
                difficulty="medium",
                description="Key is off the shortest path and requires backtracking.",
                teaches=["backtrack_to_known_key"],
                level=Level(
                    id="key_door_medium", name="Key Off Path", split="practice",
                    width=8, height=8, start=[0, 0], goal=[7, 7],
                    walls=[[4, 0], [4, 1], [4, 2], [4, 3], [4, 4]],
                    keys=[{"color": "red", "pos": [0, 6]}],
                    doors=[{"color": "red", "pos": [4, 5], "locked": True}],
                    traps=[], switches=[], max_steps=40, target_skill="key_door_reasoning",
                ),
            ),
            CurriculumWorld(
                id="key_door_hard_decoy",
                difficulty="hard",
                description="Wrong-color decoy key is closer than the correct key.",
                teaches=["match_key_color_to_door"],
                level=Level(
                    id="key_door_hard_decoy", name="Decoy Key Test", split="practice",
                    width=8, height=8, start=[0, 0], goal=[7, 7],
                    walls=[[4, 0], [4, 1], [4, 2], [4, 3], [4, 4]],
                    keys=[{"color": "green", "pos": [1, 0]}, {"color": "red", "pos": [2, 6]}],
                    doors=[{"color": "red", "pos": [4, 5], "locked": True}],
                    traps=[], switches=[], max_steps=45, target_skill="key_door_reasoning",
                ),
            ),
        ],
    )


def _trap_curriculum(diag: Diagnosis) -> Curriculum:
    return Curriculum(
        id="trap_avoidance_curriculum",
        source_failure_mode="trap_blindness",
        target_skill="trap_avoidance_skill.md",
        worlds=[
            CurriculumWorld(
                id="trap_avoidance_easy",
                difficulty="easy",
                description="Single trap on the direct path, easy detour available.",
                teaches=["detect_trap", "plan_safe_path"],
                level=Level(
                    id="trap_avoidance_easy", name="Single Trap Detour", split="practice",
                    width=6, height=6, start=[0, 0], goal=[5, 0],
                    walls=[],
                    keys=[], doors=[],
                    traps=[{"pos": [3, 0]}],
                    switches=[], max_steps=20, target_skill="trap_avoidance",
                ),
            ),
            CurriculumWorld(
                id="trap_avoidance_medium",
                difficulty="medium",
                description="Multiple traps forming a barrier; must find gap.",
                teaches=["navigate_trap_field"],
                level=Level(
                    id="trap_avoidance_medium", name="Trap Barrier", split="practice",
                    width=8, height=8, start=[0, 0], goal=[7, 0],
                    walls=[],
                    keys=[], doors=[],
                    traps=[{"pos": [3, 0]}, {"pos": [3, 1]}, {"pos": [3, 2]}, {"pos": [4, 0]}, {"pos": [4, 1]}],
                    switches=[], max_steps=30, target_skill="trap_avoidance",
                ),
            ),
            CurriculumWorld(
                id="trap_avoidance_hard",
                difficulty="hard",
                description="Traps surround the goal; only one safe approach.",
                teaches=["precise_trap_navigation"],
                level=Level(
                    id="trap_avoidance_hard", name="Trap Ring", split="practice",
                    width=8, height=8, start=[0, 0], goal=[6, 6],
                    walls=[],
                    keys=[], doors=[],
                    traps=[{"pos": [5, 6]}, {"pos": [6, 5]}, {"pos": [7, 6]}, {"pos": [6, 7]}, {"pos": [5, 5]}],
                    switches=[], max_steps=35, target_skill="trap_avoidance",
                ),
            ),
        ],
    )


def _switch_curriculum(diag: Diagnosis) -> Curriculum:
    return Curriculum(
        id="switch_planning_curriculum",
        source_failure_mode="missing_switch_planning",
        target_skill="switch_planning_skill.md",
        worlds=[
            CurriculumWorld(
                id="switch_easy",
                difficulty="easy",
                description="Switch is visible and adjacent to wall it opens.",
                teaches=["identify_switch", "activate_switch"],
                level=Level(
                    id="switch_easy", name="Simple Switch", split="practice",
                    width=6, height=6, start=[0, 0], goal=[5, 5],
                    walls=[[3, 0], [3, 1], [3, 2], [3, 3], [3, 4]],
                    keys=[], doors=[], traps=[],
                    switches=[{"pos": [2, 4], "target": [3, 4], "effect": "open"}],
                    max_steps=25, target_skill="switch_planning",
                ),
            ),
            CurriculumWorld(
                id="switch_medium",
                difficulty="medium",
                description="Switch is far from the wall it opens.",
                teaches=["plan_switch_route"],
                level=Level(
                    id="switch_medium", name="Remote Switch", split="practice",
                    width=8, height=8, start=[0, 0], goal=[7, 7],
                    walls=[[4, 0], [4, 1], [4, 2], [4, 3], [4, 4], [4, 5], [4, 6]],
                    keys=[], doors=[], traps=[],
                    switches=[{"pos": [0, 7], "target": [4, 6], "effect": "open"}],
                    max_steps=40, target_skill="switch_planning",
                ),
            ),
            CurriculumWorld(
                id="switch_hard",
                difficulty="hard",
                description="Two switches required, must activate in correct order.",
                teaches=["multi_switch_planning"],
                level=Level(
                    id="switch_hard", name="Two Switches", split="practice",
                    width=8, height=8, start=[0, 0], goal=[7, 7],
                    walls=[[3, 0], [3, 1], [3, 2], [3, 3], [3, 4], [3, 5], [6, 3], [6, 4], [6, 5], [6, 6], [6, 7]],
                    keys=[], doors=[], traps=[],
                    switches=[
                        {"pos": [0, 6], "target": [3, 5], "effect": "open"},
                        {"pos": [5, 7], "target": [6, 7], "effect": "open"},
                    ],
                    max_steps=50, target_skill="switch_planning",
                ),
            ),
        ],
    )


def _backtracking_curriculum(diag: Diagnosis) -> Curriculum:
    return Curriculum(
        id="backtracking_curriculum",
        source_failure_mode="poor_backtracking",
        target_skill="backtracking_skill.md",
        worlds=[
            CurriculumWorld(
                id="backtrack_easy",
                difficulty="easy",
                description="Dead end requires simple backtrack.",
                teaches=["detect_dead_end", "backtrack"],
                level=Level(
                    id="backtrack_easy", name="Simple Backtrack", split="practice",
                    width=6, height=6, start=[0, 0], goal=[5, 5],
                    walls=[[2, 0], [2, 1], [2, 2], [2, 3]],
                    keys=[{"color": "red", "pos": [1, 4]}],
                    doors=[{"color": "red", "pos": [2, 4], "locked": True}],
                    traps=[], switches=[], max_steps=30, target_skill="backtracking",
                ),
            ),
        ],
    )


CURRICULUM_GENERATORS: dict[str, callable] = {
    "missing_key_door_reasoning": _key_door_curriculum,
    "trap_blindness": _trap_curriculum,
    "missing_switch_planning": _switch_curriculum,
    "poor_backtracking": _backtracking_curriculum,
}


def generate_curriculum(diag: Diagnosis) -> Curriculum | None:
    """Generate a curriculum from a diagnosis."""
    gen = CURRICULUM_GENERATORS.get(diag.failure_mode)
    if gen is None:
        return None
    curriculum = gen(diag)
    curriculum.source = "mock"
    return curriculum


def generate_all_curricula(diagnoses: list[Diagnosis]) -> list[Curriculum]:
    """Generate curricula for all diagnoses."""
    results: list[Curriculum] = []
    for d in diagnoses:
        c = generate_curriculum(d)
        if c is not None:
            results.append(c)
    return results


def save_curricula(curricula: list[Curriculum]) -> list[Path]:
    """Save generated curricula to JSON files."""
    CURRICULA_GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for c in curricula:
        path = CURRICULA_GENERATED_DIR / f"{c.id}.json"
        with open(path, "w") as f:
            json.dump(c.model_dump(), f, indent=2, default=str)
        paths.append(path)
    return paths
