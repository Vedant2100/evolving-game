"""Tests for failure diagnosis."""

import pytest
from evogym.models import Trace, TraceStep, TraceEvent
from evogym.diagnosis import diagnose_trace


def _make_trace(events: list[TraceEvent], success: bool = False, reason: str = "") -> Trace:
    return Trace(
        level_id="test_level",
        agent="test_agent",
        success=success,
        failure_reason=reason,
        steps=[TraceStep(pos=[0, 0], action="right")],
        events=events,
        step_count=1,
    )


class TestKeyDoorDiagnosis:
    def test_locked_door_without_key(self):
        events = [TraceEvent(type="hit_locked_door", color="red", pos=[5, 5])]
        trace = _make_trace(events, success=False, reason="stuck")
        diagnoses = diagnose_trace(trace)
        modes = {d.failure_mode for d in diagnoses}
        assert "missing_key_door_reasoning" in modes


class TestTrapDiagnosis:
    def test_trap_step(self):
        events = [TraceEvent(type="stepped_trap", pos=[3, 0])]
        trace = _make_trace(events, success=False, reason="Stepped on trap")
        diagnoses = diagnose_trace(trace)
        modes = {d.failure_mode for d in diagnoses}
        assert "trap_blindness" in modes


class TestSwitchDiagnosis:
    def test_no_switch_activated(self):
        trace = Trace(
            level_id="test_switch",
            agent="test",
            success=False,
            failure_reason="Exceeded step budget",
            steps=[TraceStep(pos=[i, 0], action="right") for i in range(25)],
            events=[],
            step_count=25,
        )
        diagnoses = diagnose_trace(trace)
        modes = {d.failure_mode for d in diagnoses}
        assert "missing_switch_planning" in modes


class TestDecoyDiagnosis:
    def test_picked_wrong_key(self):
        events = [
            TraceEvent(type="picked_key", color="green", pos=[1, 1]),
            TraceEvent(type="hit_locked_door", color="red", pos=[5, 5]),
        ]
        trace = _make_trace(events, success=False, reason="stuck")
        diagnoses = diagnose_trace(trace)
        modes = {d.failure_mode for d in diagnoses}
        assert "decoy_overfitting" in modes
