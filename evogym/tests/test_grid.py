"""Tests for the grid-world engine."""

import pytest
from evogym.models import Level, KeyObj, DoorObj, TrapObj, SwitchObj
from evogym.grid import GridState


def _simple_level(**overrides) -> Level:
    defaults = dict(
        id="test", name="Test", width=5, height=5,
        start=[0, 0], goal=[4, 4], walls=[], keys=[], doors=[],
        traps=[], switches=[], max_steps=20,
    )
    defaults.update(overrides)
    return Level(**defaults)


class TestMovement:
    def test_move_right(self):
        state = GridState(_simple_level())
        state.step("right")
        assert state.pos == [1, 0]

    def test_move_down(self):
        state = GridState(_simple_level())
        state.step("down")
        assert state.pos == [0, 1]

    def test_boundary_blocks(self):
        state = GridState(_simple_level())
        state.step("left")
        assert state.pos == [0, 0]  # Can't go left from (0,0)
        state.step("up")
        assert state.pos == [0, 0]  # Can't go up from (0,0)


class TestWalls:
    def test_wall_blocks_movement(self):
        level = _simple_level(walls=[[1, 0]])
        state = GridState(level)
        state.step("right")
        assert state.pos == [0, 0]  # Blocked by wall


class TestKeys:
    def test_pickup_key(self):
        level = _simple_level(keys=[KeyObj(color="red", pos=[1, 0])])
        state = GridState(level)
        state.step("right")
        assert "red" in state.inventory

    def test_key_event_recorded(self):
        level = _simple_level(keys=[KeyObj(color="red", pos=[1, 0])])
        state = GridState(level)
        state.step("right")
        events = [e for e in state.trace_events if e.type == "picked_key"]
        assert len(events) == 1
        assert events[0].color == "red"


class TestDoors:
    def test_locked_door_blocks_without_key(self):
        level = _simple_level(doors=[DoorObj(color="red", pos=[1, 0], locked=True)])
        state = GridState(level)
        state.step("right")
        assert state.pos == [0, 0]  # Blocked

    def test_locked_door_opens_with_key(self):
        level = _simple_level(
            keys=[KeyObj(color="red", pos=[1, 0])],
            doors=[DoorObj(color="red", pos=[2, 0], locked=True)],
        )
        state = GridState(level)
        state.step("right")  # Pick up key at (1,0)
        assert "red" in state.inventory
        state.step("right")  # Unlock door at (2,0)
        assert state.pos == [2, 0]
        assert "red" not in state.inventory  # Key consumed

    def test_wrong_color_key_doesnt_open(self):
        level = _simple_level(
            keys=[KeyObj(color="blue", pos=[1, 0])],
            doors=[DoorObj(color="red", pos=[2, 0], locked=True)],
        )
        state = GridState(level)
        state.step("right")  # Pick up blue key
        state.step("right")  # Try red door
        assert state.pos == [1, 0]  # Blocked


class TestTraps:
    def test_trap_causes_failure(self):
        level = _simple_level(traps=[TrapObj(pos=[1, 0])])
        state = GridState(level)
        state.step("right")
        assert state.done
        assert not state.success
        assert state.failure_reason == "Stepped on trap"


class TestGoal:
    def test_reaching_goal(self):
        level = _simple_level(start=[3, 4], goal=[4, 4])
        state = GridState(level)
        state.step("right")
        assert state.done
        assert state.success


class TestStepBudget:
    def test_exceeding_budget(self):
        level = _simple_level(max_steps=2)
        state = GridState(level)
        state.step("right")
        state.step("left")  # Back to start, budget exhausted
        assert state.done
        assert not state.success


class TestSwitches:
    def test_switch_opens_wall(self):
        level = _simple_level(
            walls=[[2, 0]],
            switches=[SwitchObj(pos=[1, 0], target=[2, 0], effect="open")],
        )
        state = GridState(level)
        assert (2, 0) in state.walls
        state.step("right")  # Activate switch
        assert (2, 0) not in state.walls  # Wall removed
