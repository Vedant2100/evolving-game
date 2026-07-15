"""Agent runner — execute an agent on a level and produce a trace."""

from __future__ import annotations

from .grid import GridState
from .models import Level, Trace
from .trace import make_run_id


def run_agent(agent_fn, level: Level, agent_name: str = "agent") -> Trace:
    """Run an agent function on a level, returning a full trace.

    agent_fn(state: GridState) -> str   — returns an action string.
    """
    state = GridState(level)
    state.agent_name = agent_name
    run_id = make_run_id(agent_name)

    while not state.done:
        action = agent_fn(state)
        state.step(action)

    return Trace(
        run_id=run_id,
        level_id=level.id,
        agent=agent_name,
        success=state.success,
        failure_reason=state.failure_reason,
        steps=state.trace_steps,
        events=state.trace_events,
        step_count=state.step_count,
    )
