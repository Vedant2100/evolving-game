"""Tests for curriculum generation."""

import pytest
from evogym.models import Diagnosis
from evogym.curriculum import generate_curriculum, generate_all_curricula


def _make_diagnosis(failure_mode: str) -> Diagnosis:
    return Diagnosis(
        failure_id="test",
        level_id="test",
        failure_mode=failure_mode,
        missing_capability="test capability",
        evidence=["test evidence"],
        recommended_practice_worlds=[],
    )


class TestCurriculumGeneration:
    def test_key_door_creates_3_worlds(self):
        diag = _make_diagnosis("missing_key_door_reasoning")
        curriculum = generate_curriculum(diag)
        assert curriculum is not None
        assert len(curriculum.worlds) == 3
        difficulties = {w.difficulty for w in curriculum.worlds}
        assert "easy" in difficulties
        assert "medium" in difficulties
        assert "hard" in difficulties

    def test_trap_creates_3_worlds(self):
        diag = _make_diagnosis("trap_blindness")
        curriculum = generate_curriculum(diag)
        assert curriculum is not None
        assert len(curriculum.worlds) == 3

    def test_switch_creates_3_worlds(self):
        diag = _make_diagnosis("missing_switch_planning")
        curriculum = generate_curriculum(diag)
        assert curriculum is not None
        assert len(curriculum.worlds) == 3

    def test_practice_levels_are_playable(self):
        """Each generated practice level should have valid structure."""
        diag = _make_diagnosis("missing_key_door_reasoning")
        curriculum = generate_curriculum(diag)
        for world in curriculum.worlds:
            assert world.level is not None
            assert world.level.width > 0
            assert world.level.height > 0
            assert world.level.start != world.level.goal

    def test_all_curricula(self):
        diagnoses = [
            _make_diagnosis("missing_key_door_reasoning"),
            _make_diagnosis("trap_blindness"),
        ]
        curricula = generate_all_curricula(diagnoses)
        assert len(curricula) == 2
