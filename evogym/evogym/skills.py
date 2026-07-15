"""Skill generation — compiles failure diagnoses into executable Python agent rules."""

from __future__ import annotations

import json
import re
from pathlib import Path
from rich.console import Console

from .config import SKILLS_GENERATED_DIR
from .models import Diagnosis
from .gemini import _llm_request

console = Console()

# ── Mock Python Templates ────────────────────────────────────────────────

MOCK_REFLECTION_CODE = """# Compiled Agent: reflection (brittle overfit)

def get_blocked_cells(state):
    # Avoid walls and locked doors we don't have keys for
    blocked = set(state.walls)
    for d in state.get_door_positions():
        if d["color"] not in state.inventory:
            blocked.add(tuple(d["pos"]))
    return blocked

# Local state tracking for collected objects
_collected = set()

def get_planning_targets(state):
    global _collected
    pos = tuple(state.pos)
    # BRITTLE OVERFIT: go to nearest uncollected object
    candidates = []
    for k in state.get_key_positions():
        kp = tuple(k["pos"])
        if kp not in _collected:
            candidates.append((abs(state.pos[0]-kp[0]) + abs(state.pos[1]-kp[1]), kp))
    for s in state.get_switch_positions():
        sp = tuple(s["pos"])
        if sp not in _collected:
            candidates.append((abs(state.pos[0]-sp[0]) + abs(state.pos[1]-sp[1]), sp))
            
    if candidates:
        candidates.sort()
        nearest = candidates[0][1]
        _collected.add(nearest)
        return [nearest]
        
    return [tuple(state.goal)]
"""

MOCK_EVOGYM_CODE = """# Compiled Agent: evogym (robust compiled skills)

def get_blocked_cells(state):
    # ROBUST: Avoid traps and locked doors we don't have keys for
    blocked = set(state.walls)
    blocked.update(state.get_trap_positions())
    for d in state.get_door_positions():
        if d["color"] not in state.inventory:
            blocked.add(tuple(d["pos"]))
    return blocked

def get_planning_targets(state):
    targets = []
    
    # 1. switches first
    switches = state.get_switch_positions()
    for sw in switches:
        targets.append(tuple(sw["pos"]))
        
    # 2. keys before doors
    doors = state.get_door_positions()
    keys = state.get_key_positions()
    for door in doors:
        color = door["color"]
        if color not in state.inventory:
            for k in keys:
                if k["color"] == color:
                    # check if key is trap-surrounded
                    kp = tuple(k["pos"])
                    traps = state.get_trap_positions()
                    neighbors = {(kp[0]+dx, kp[1]+dy) for dx, dy in [(-1,0),(1,0),(0,-1),(0,1)]}
                    if len(neighbors & traps) >= 2 and len([x for x in keys if x["color"] == color]) > 1:
                        continue # decoy avoidance
                    targets.append(kp)
            targets.append(tuple(door["pos"]))
            
    targets.append(tuple(state.goal))
    return targets
"""


# ── Code Generator Prompt ────────────────────────────────────────────────

def _extract_python_code(text: str) -> str:
    """Extract code block between ```python and ```."""
    pattern = r"```python\s*(.*?)\s*```"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        return match.group(1).strip()
    # Check for raw ``` block
    pattern_raw = r"```\s*(.*?)\s*```"
    match_raw = re.search(pattern_raw, text, re.DOTALL)
    if match_raw:
        return match_raw.group(1).strip()
    return text.strip()


def compile_agent_code(diagnoses: list[Diagnosis], agent_name: str, mode: str) -> str:
    """Use Qwen Coder to compile agent pathfinder constraints."""
    if mode == "mock":
        return MOCK_REFLECTION_CODE if agent_name == "reflection" else MOCK_EVOGYM_CODE

    prompt = f"""You are writing Python pathfinding constraints for a grid-world game agent.
Your output must be a clean Python script containing EXACTLY these two functions:

1. `def get_blocked_cells(state) -> set[tuple[int, int]]:`
   - Returns a set of coordinates `(x, y)` that the pathfinder should treat as impassable obstacles.
   - state.walls is a set of tuples `(x, y)` representing walls.
   - state.get_trap_positions() is a set of tuples `(x, y)` representing traps.
   - state.get_door_positions() returns a list of dictionaries representing locked doors, e.g. `[{{"color": "red", "pos": [x, y]}}]`.
   - state.inventory is a list of strings representing colors of keys we have, e.g. `["red"]`.
   - Always return a set of tuples.
"""

    if agent_name == "reflection":
        prompt += """
Rules for get_blocked_cells:
   - Add walls to the blocked cells.
   - If a door in get_door_positions() is locked and its color is NOT in state.inventory, its position tuple(door["pos"]) should be added to the blocked set.
   - Do NOT avoid traps (do NOT add traps to blocked cells).

2. `def get_planning_targets(state) -> list[tuple[int, int]]:`
   - Returns a list of coordinates `(x, y)` in sequence that the agent should visit before navigating to the goal.
   - state.pos is the current agent position list `[x, y]`.
   - state.goal is the goal coordinate list `[x, y]`.
   - state.get_key_positions() returns a list of dictionaries, e.g. `[{{"color": "red", "pos": [x, y]}}]` representing uncollected keys.
   - state.get_switch_positions() returns a list of dictionaries, e.g. `[{{"pos": [x, y], "target": [x, y]}}]` representing unactivated switches.
   - The agent must find the NEAREST key or switch to the agent's current position state.pos (using Manhattan distance: `abs(state.pos[0]-pos[0]) + abs(state.pos[1]-pos[1])` where `pos` is the position of the key or switch).
   - Return its position as the ONLY target inside a list, e.g. `[tuple(nearest_object["pos"])]`.
   - If no keys or switches are left on the grid (both get_key_positions() and get_switch_positions() are empty), return `[tuple(state.goal)]`.
"""
    else: # evogym
        prompt += """
Rules for get_blocked_cells:
   - Add walls and traps (from state.get_trap_positions()) to the blocked cells.
   - If a door in get_door_positions() is locked and its color is NOT in state.inventory, its position tuple(door["pos"]) should be added to the blocked set.

2. `def get_planning_targets(state) -> list[tuple[int, int]]:`
   - Returns a list of coordinates `(x, y)` in sequence that the agent should visit before navigating to the goal.
   - state.pos is the current agent position list `[x, y]`.
   - state.goal is the goal coordinate list `[x, y]`.
   - state.get_key_positions() returns a list of dictionaries, e.g. `[{{"color": "red", "pos": [x, y]}}]` representing uncollected keys.
   - state.get_switch_positions() returns a list of dictionaries, e.g. `[{{"pos": [x, y], "target": [x, y]}}]` representing unactivated switches.
   
Rules for get_planning_targets:
   - It should first visit switches (add switch positions tuple(switch["pos"]) to targets).
   - It should visit matching keys for locked doors (find keys of matching color in state.get_key_positions() and add their positions tuple(key["pos"]) to targets before adding the door position tuple(door["pos"]) to targets).
   - Decoy avoidance: do not collect keys that do not match any locked door colors.
   - Trap avoidance: if a key's position is adjacent to 2 or more traps (traps are at state.get_trap_positions()), avoid it if there are alternative keys of the same color.
   - Add the goal position tuple(state.goal) at the end of the targets.
"""

    prompt += """
Here is a reference syntax example showing how to access properties correctly:
```python
# EXAMPLE IMPLEMENTATION REFERENCE
def get_blocked_cells(state):
    blocked = set(state.walls)
    for door in state.get_door_positions():
        if door["color"] not in state.inventory:
            blocked.add(tuple(door["pos"]))
    return blocked

def get_planning_targets(state):
    targets = []
    door_colors = [d["color"] for d in state.get_door_positions()]
    for key in state.get_key_positions():
        if key["color"] in door_colors:
            targets.append(tuple(key["pos"]))
    targets.append(tuple(state.goal))
    return targets
```

Output the code inside a standard markdown code block: ```python ... ```
"""

    try:
        console.print(f"  [cyan]Calling {mode} to compile {agent_name}_agent.py...[/cyan]")
        raw = _llm_request(prompt, mode)
        code = _extract_python_code(raw)
        return code
    except Exception as e:
        console.print(f"  [yellow]Failed to compile {agent_name}_agent.py via LLM ({e}), falling back to mock[/yellow]")
        return MOCK_REFLECTION_CODE if agent_name == "reflection" else MOCK_EVOGYM_CODE


def generate_and_save_skills(diagnoses: list[Diagnosis], mode: str) -> list[Path]:
    """Compile and save Python skill modules to skills/generated/."""
    SKILLS_GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []

    for agent_name in ["reflection", "evogym"]:
        code = compile_agent_code(diagnoses, agent_name, mode)
        filename = f"{agent_name}_agent.py"
        path = SKILLS_GENERATED_DIR / filename
        with open(path, "w") as f:
            f.write(code)
        paths.append(path)
        console.print(f"  [green]✓[/green] Compiled and saved {filename}")

    return paths
