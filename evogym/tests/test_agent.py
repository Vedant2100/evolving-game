"""Tests for agent behaviors."""

import pytest
from evogym.models import Level, KeyObj, DoorObj, TrapObj
from evogym.agent import make_baseline_agent, make_reflection_agent, make_evogym_agent
from evogym.runner import run_agent


def _key_door_level() -> Level:
    """Level requiring key-before-door reasoning.
    Wall spans full height except at the locked door position."""
    return Level(
        id="test_kd", name="Test Key Door", width=8, height=8,
        start=[0, 0], goal=[7, 7],
        walls=[[3, 0], [3, 1], [3, 2], [3, 3], [3, 4], [3, 6], [3, 7]],
        keys=[KeyObj(color="red", pos=[1, 3])],
        doors=[DoorObj(color="red", pos=[3, 5], locked=True)],
        traps=[], switches=[], max_steps=40,
        target_skill="key_door_reasoning",
    )


def _decoy_level() -> Level:
    """Level with a decoy key that traps the reflection agent."""
    return Level(
        id="test_decoy", name="Test Decoy", width=8, height=8,
        start=[0, 0], goal=[7, 7],
        walls=[[4, 0], [4, 1], [4, 2], [4, 3], [4, 4]],
        keys=[
            KeyObj(color="green", pos=[1, 1]),  # Decoy - closer
            KeyObj(color="red", pos=[0, 6]),     # Correct - farther
        ],
        doors=[DoorObj(color="red", pos=[4, 5], locked=True)],
        traps=[], switches=[], max_steps=50,
        target_skill="decoy_avoidance",
    )


class TestBaselineAgent:
    def test_fails_key_door_level(self):
        level = _key_door_level()
        agent = make_baseline_agent()
        trace = run_agent(agent, level, "baseline")
        assert not trace.success, "Baseline should fail key-door level"


class TestReflectionAgent:
    def test_picks_up_decoy(self):
        """Reflection agent picks up nearest key (decoy), should still struggle."""
        level = _decoy_level()
        agent = make_reflection_agent()
        trace = run_agent(agent, level, "reflection")
        # Reflection picks up the nearest (green/decoy) key first
        picked_events = [e for e in trace.events if e.type == "picked_key"]
        if picked_events:
            assert picked_events[0].color == "green", "Reflection should grab nearest (decoy) key first"


class TestEvoGymAgent:
    def test_solves_key_door(self):
        """EvoGym agent should solve key-door levels."""
        level = _key_door_level()
        agent = make_evogym_agent()
        trace = run_agent(agent, level, "evogym")
        assert trace.success, f"EvoGym should solve key-door level, got: {trace.failure_reason}"

    def test_avoids_decoy(self):
        """EvoGym agent should prefer matching key over decoy."""
        level = _decoy_level()
        agent = make_evogym_agent()
        trace = run_agent(agent, level, "evogym")
        # Should succeed by getting the red key
        assert trace.success, f"EvoGym should solve decoy level, got: {trace.failure_reason}"
