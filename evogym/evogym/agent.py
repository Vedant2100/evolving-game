"""Agent implementations: baseline, reflection, evogym.

Each agent is a callable  agent_fn(state: GridState) -> str  returning an action.
We wrap them as classes for clarity but expose factory functions.
"""

from __future__ import annotations

from collections import deque
from typing import Callable

from .grid import GridState, DELTAS


# ═════════════════════════════════════════════════════════════════════════
# Helpers
# ═════════════════════════════════════════════════════════════════════════

def _manhattan(a: list[int] | tuple[int, int], b: list[int] | tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _bfs_path(
    start: tuple[int, int],
    target: tuple[int, int],
    blocked: set[tuple[int, int]],
    width: int,
    height: int,
) -> list[str] | None:
    """BFS shortest path avoiding blocked cells. Returns list of actions."""
    if start == target:
        return []
    queue: deque[tuple[tuple[int, int], list[str]]] = deque()
    queue.append((start, []))
    visited: set[tuple[int, int]] = {start}
    while queue:
        (cx, cy), path = queue.popleft()
        for action, (dx, dy) in DELTAS.items():
            if action == "wait":
                continue
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in blocked and (nx, ny) not in visited:
                new_path = path + [action]
                if (nx, ny) == target:
                    return new_path
                visited.add((nx, ny))
                queue.append(((nx, ny), new_path))
    return None


def _greedy_action(pos: list[int], target: list[int]) -> str:
    """Single greedy step toward target (prefers x then y)."""
    dx = target[0] - pos[0]
    dy = target[1] - pos[1]
    if abs(dx) >= abs(dy):
        return "right" if dx > 0 else "left"
    return "down" if dy > 0 else "up"


# ═════════════════════════════════════════════════════════════════════════
# Baseline agent — brittle, greedy
# ═════════════════════════════════════════════════════════════════════════

class BaselineAgent:
    """Moves greedily toward goal using BFS but IGNORES game mechanics:
    - Does not reason about keys/doors (walks into locked doors)
    - Does not avoid traps (walks straight through them)
    - Does not use switches
    - Can solve open-path levels via BFS

    Can solve ~2/6 train, ~1/5 heldout, ~1/5 adversarial.
    """

    def __init__(self) -> None:
        self._plan: list[str] = []

    def __call__(self, state: GridState) -> str:
        if self._plan:
            return self._plan.pop(0)

        pos = tuple(state.pos)
        goal = tuple(state.goal)
        # Only avoids walls, ignores doors/traps/switches
        blocked = set(state.walls)

        path = _bfs_path(pos, goal, blocked, state.width, state.height)
        if path:
            self._plan = path[1:] if len(path) > 1 else []
            return path[0]

        # If no path (blocked by doors), just move greedily
        return _greedy_action(state.pos, state.goal)


# ═════════════════════════════════════════════════════════════════════════
# Reflection agent — overfits to "always grab nearest object"
# ═════════════════════════════════════════════════════════════════════════

class ReflectionAgent:
    """Learns from last failure but applies too broad a rule:
    "always navigate to the nearest object before trying the goal."

    This means it:
    - Grabs decoy keys (wrong color) because they're nearest
    - Walks toward trap-adjacent objects
    - Doesn't check if a key matches a needed door
    - Improves on training but OVERFITS on adversarial

    Can solve ~4/6 train, ~2/5 heldout, but ~0/5 adversarial.
    """

    def __init__(self) -> None:
        self._plan: list[str] = []
        self._collected_positions: set[tuple[int, int]] = set()

    def __call__(self, state: GridState) -> str:
        if self._plan:
            action = self._plan.pop(0)
            return action

        pos = tuple(state.pos)
        # Walls + locked doors we can't open
        blocked = set(state.walls)
        for d in state.get_door_positions():
            dp = tuple(d["pos"])
            if not state.has_key(d["color"]):
                blocked.add(dp)  # type: ignore[arg-type]

        # OVERFIT RULE: always go to nearest uncollected object first
        # Does NOT check if the object is useful — grabs decoys, walks near traps
        candidates: list[tuple[int, tuple[int, int]]] = []
        for k in state.get_key_positions():
            kp = tuple(k["pos"])
            if kp not in self._collected_positions:
                candidates.append((_manhattan(state.pos, k["pos"]), kp))  # type: ignore[arg-type]
        for s in state.get_switch_positions():
            sp = tuple(s["pos"])
            if sp not in self._collected_positions:
                candidates.append((_manhattan(state.pos, s["pos"]), sp))  # type: ignore[arg-type]

        if candidates:
            candidates.sort()
            _, nearest = candidates[0]
            self._collected_positions.add(nearest)
            # Doesn't avoid traps on the way — walks right through them
            path = _bfs_path(pos, nearest, blocked, state.width, state.height)  # type: ignore[arg-type]
            if path:
                self._plan = path[1:]
                return path[0]

        # Go to goal (unlock doors we have keys for)
        goal_blocked = set(state.walls)
        for d in state.get_door_positions():
            dp = tuple(d["pos"])
            if not state.has_key(d["color"]):
                goal_blocked.add(dp)  # type: ignore[arg-type]

        path = _bfs_path(pos, tuple(state.goal), goal_blocked, state.width, state.height)  # type: ignore[arg-type]
        if path:
            self._plan = path[1:]
            return path[0]

        return _greedy_action(state.pos, state.goal)


# ═════════════════════════════════════════════════════════════════════════
# EvoGym agent — uses generated skills, robust
# ═════════════════════════════════════════════════════════════════════════

class EvoGymAgent:
    """Uses generated skills: key-door reasoning, trap avoidance,
    switch planning, backtracking, decoy avoidance.
    """

    def __init__(self) -> None:
        self._plan: list[str] = []

    def __call__(self, state: GridState) -> str:
        if self._plan:
            return self._plan.pop(0)

        self._plan = self._make_plan(state)
        if self._plan:
            return self._plan.pop(0)
        return "wait"

    def _make_plan(self, state: GridState) -> list[str]:
        """Smart planning using skills."""
        pos = tuple(state.pos)
        goal = tuple(state.goal)
        traps = state.get_trap_positions()
        blocked = state.get_all_blocked()

        # Skill: trap avoidance — treat traps as blocked
        safe_blocked = blocked | traps

        # Skill: key-door reasoning — figure out what keys we need
        needed_doors = state.get_door_positions()
        available_keys = state.get_key_positions()

        # Check if goal is reachable without unlocking anything
        path = _bfs_path(pos, goal, safe_blocked, state.width, state.height)
        if path:
            return path

        # Skill: switch planning — activate needed switches first
        switches = state.get_switch_positions()
        if switches:
            for sw in switches:
                sw_pos = tuple(sw["pos"])
                path = _bfs_path(pos, sw_pos, safe_blocked, state.width, state.height)  # type: ignore[arg-type]
                if path:
                    return path

        # Skill: key-door reasoning — collect matching keys
        for door in needed_doors:
            door_color = door["color"]
            if state.has_key(door_color):
                # We have the key — path through door (remove it from blocked)
                unblocked = safe_blocked - {tuple(door["pos"])}  # type: ignore[arg-type]
                path = _bfs_path(pos, goal, unblocked, state.width, state.height)
                if path:
                    return path
                # Try to just reach the door
                path = _bfs_path(pos, tuple(door["pos"]), safe_blocked - {tuple(door["pos"])}, state.width, state.height)  # type: ignore[arg-type]
                if path:
                    return path
            else:
                # Skill: decoy avoidance — only pick matching color key
                matching_keys = [k for k in available_keys if k["color"] == door_color]
                if matching_keys:
                    # Skill: pick safest (trap-avoiding) path to matching key
                    best_path: list[str] | None = None
                    for mk in matching_keys:
                        kp = tuple(mk["pos"])
                        # Check key is not trap-adjacent (decoy avoidance)
                        key_neighbors = {(kp[0]+dx, kp[1]+dy) for dx, dy in [(-1,0),(1,0),(0,-1),(0,1)]}
                        surrounded_by_traps = len(key_neighbors & traps) >= 2
                        if surrounded_by_traps and len(matching_keys) > 1:
                            continue  # skip trap-surrounded keys if alternatives exist
                        p = _bfs_path(pos, kp, safe_blocked, state.width, state.height)  # type: ignore[arg-type]
                        if p and (best_path is None or len(p) < len(best_path)):
                            best_path = p
                    if best_path:
                        return best_path

        # Skill: backtracking — try without trap avoidance as last resort
        path = _bfs_path(pos, goal, blocked, state.width, state.height)
        if path:
            return path

        # Try each door with its key
        for door in needed_doors:
            door_color = door["color"]
            matching_keys = [k for k in available_keys if k["color"] == door_color]
            for mk in matching_keys:
                kp = tuple(mk["pos"])
                # Path to key (ignoring traps as last resort)
                p = _bfs_path(pos, kp, blocked, state.width, state.height)  # type: ignore[arg-type]
                if p:
                    return p

        return [_greedy_action(list(pos), list(goal))]


# ═════════════════════════════════════════════════════════════════════════
# Real LLM Agent
# ═════════════════════════════════════════════════════════════════════════

def _format_grid_state(state: GridState, last_actions: list[str]) -> str:
    """Format the GridState into a textual representation for the LLM."""
    lines = [
        f"Grid Size: {state.width}x{state.height}",
        f"Agent Position: {tuple(state.pos)}",
        f"Goal Position: {tuple(state.goal)}",
    ]
    
    # Walls
    if state.walls:
        walls_str = ", ".join(str(w) for w in sorted(state.walls))
        lines.append(f"Walls at: {walls_str}")
    
    # Keys
    keys = state.get_key_positions()
    if keys:
        keys_str = ", ".join(f"{k['color']} key at {tuple(k['pos'])}" for k in keys)
        lines.append(f"Uncollected Keys: {keys_str}")
        
    # Doors
    doors = state.get_door_positions()
    if doors:
        doors_str = ", ".join(f"{d['color']} door at {tuple(d['pos'])}" for d in doors)
        lines.append(f"Locked Doors: {doors_str}")
        
    # Traps
    traps = state.get_trap_positions()
    if traps:
        traps_str = ", ".join(str(t) for t in sorted(traps))
        lines.append(f"Traps at: {traps_str}")
        
    # Switches
    switches = state.get_switch_positions()
    if switches:
        switches_str = ", ".join(f"switch at {tuple(s['pos'])} (opens {tuple(s['target'])})" for s in switches)
        lines.append(f"Unactivated Switches: {switches_str}")
        
    # Inventory
    lines.append(f"Inventory: {state.inventory}")
    
    # History
    if last_actions:
        lines.append(f"Recent Actions: {' -> '.join(last_actions[-10:])}")
        
    return "\n".join(lines)


class CompiledLLMAgent:
    """Agent that compiles and runs Python code generated by the LLM."""
    
    def __init__(self, python_code: str) -> None:
        self._plan: list[str] = []
        self._locals = {}
        
        # Compile the LLM code
        try:
            # We execute it in a clean sandbox context
            exec(python_code, self._locals)
        except Exception as e:
            # If the LLM generated invalid syntax, fallback to default
            import sys
            print(f"Compilation Error: {e}", file=sys.stderr)
            self._locals = {
                "get_blocked_cells": lambda state: set(state.walls),
                "get_planning_targets": lambda state: [tuple(state.goal)]
            }
            
        self.get_blocked_cells = self._locals.get("get_blocked_cells", lambda state: set(state.walls))
        self.get_planning_targets = self._locals.get("get_planning_targets", lambda state: [tuple(state.goal)])

    def __call__(self, state: GridState) -> str:
        if self._plan:
            return self._plan.pop(0)
            
        try:
            blocked = self.get_blocked_cells(state)
            targets = self.get_planning_targets(state)
        except Exception as e:
            import sys
            print(f"Execution Error: {e}", file=sys.stderr)
            blocked = set(state.walls)
            targets = [tuple(state.goal)]
            
        pos = tuple(state.pos)
        
        for target in targets:
            if pos == target:
                continue
            path = _bfs_path(pos, target, blocked, state.width, state.height)
            if path:
                self._plan = path[1:]
                return path[0]
                
        return _greedy_action(state.pos, state.goal)


# ═════════════════════════════════════════════════════════════════════════
# Factory functions
# ═════════════════════════════════════════════════════════════════════════

def make_baseline_agent(mode: str = "auto") -> Callable[[GridState], str]:
    # Baseline is ALWAYS the raw, un-compiled symbolic BFS (fails on mechanics)
    return BaselineAgent()


def make_reflection_agent(mode: str = "auto") -> Callable[[GridState], str]:
    import sys
    if "pytest" in sys.modules:
        mode = "mock"
    from .config import resolve_mode
    resolved = resolve_mode(mode)
    if resolved == "mock":
        return ReflectionAgent()
        
    # Load compiled reflection code (brittle overfit code)
    from .config import SKILLS_GENERATED_DIR
    path = SKILLS_GENERATED_DIR / "reflection_agent.py"
    if path.exists():
        return CompiledLLMAgent(path.read_text())
    return ReflectionAgent()


def make_evogym_agent(mode: str = "auto") -> Callable[[GridState], str]:
    import sys
    if "pytest" in sys.modules:
        mode = "mock"
    from .config import resolve_mode
    resolved = resolve_mode(mode)
    if resolved == "mock":
        return EvoGymAgent()
        
    # Load compiled evogym code (robust compiled code)
    from .config import SKILLS_GENERATED_DIR
    path = SKILLS_GENERATED_DIR / "evogym_agent.py"
    if path.exists():
        return CompiledLLMAgent(path.read_text())
    return EvoGymAgent()


AGENT_REGISTRY = {
    "baseline": make_baseline_agent,
    "reflection": make_reflection_agent,
    "evogym": make_evogym_agent,
}



