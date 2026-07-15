"""Grid-world engine — movement, keys, doors, traps, switches."""

from __future__ import annotations

from copy import deepcopy
from typing import Literal

from .models import Level, TraceStep, TraceEvent

Action = Literal["up", "down", "left", "right", "wait"]

DELTAS: dict[str, tuple[int, int]] = {
    "up": (0, -1),
    "down": (0, 1),
    "left": (-1, 0),
    "right": (1, 0),
    "wait": (0, 0),
}


class GridState:
    """Mutable snapshot of a running level."""

    def __init__(self, level: Level) -> None:
        self.level = level
        self.width = level.width
        self.height = level.height
        self.pos: list[int] = list(level.start)
        self.goal: list[int] = list(level.goal)
        self.walls: set[tuple[int, int]] = {tuple(w) for w in level.walls}  # type: ignore[misc]

        # Mutable copies
        self.keys: list[dict] = [{"color": k.color, "pos": list(k.pos), "collected": False} for k in level.keys]
        self.doors: list[dict] = [{"color": d.color, "pos": list(d.pos), "locked": d.locked, "open": False} for d in level.doors]
        self.traps: set[tuple[int, int]] = {tuple(t.pos) for t in level.traps}  # type: ignore[misc]
        self.switches: list[dict] = [{"pos": list(s.pos), "target": list(s.target), "effect": s.effect, "activated": False} for s in level.switches]

        self.inventory: list[str] = []
        self.step_count: int = 0
        self.max_steps: int = level.max_steps
        self.done: bool = False
        self.success: bool = False
        self.failure_reason: str = ""

        # Tracking
        self.trace_steps: list[TraceStep] = []
        self.trace_events: list[TraceEvent] = []

    # ── Queries ──────────────────────────────────────────────────────────

    def _in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def _is_wall(self, x: int, y: int) -> bool:
        return (x, y) in self.walls

    def _locked_door_at(self, x: int, y: int) -> dict | None:
        for d in self.doors:
            if d["pos"] == [x, y] and d["locked"] and not d["open"]:
                return d
        return None

    def _key_at(self, x: int, y: int) -> dict | None:
        for k in self.keys:
            if k["pos"] == [x, y] and not k["collected"]:
                return k
        return None

    def _switch_at(self, x: int, y: int) -> dict | None:
        for s in self.switches:
            if s["pos"] == [x, y] and not s["activated"]:
                return s
        return None

    def _is_trap(self, x: int, y: int) -> bool:
        return (x, y) in self.traps

    def _is_goal(self, x: int, y: int) -> bool:
        return [x, y] == self.goal

    def has_key(self, color: str) -> bool:
        return color in self.inventory

    # ── Public info for agents ───────────────────────────────────────────

    def get_key_positions(self) -> list[dict]:
        """Return uncollected keys."""
        return [{"color": k["color"], "pos": list(k["pos"])} for k in self.keys if not k["collected"]]

    def get_door_positions(self) -> list[dict]:
        """Return locked, unopened doors."""
        return [{"color": d["color"], "pos": list(d["pos"])} for d in self.doors if d["locked"] and not d["open"]]

    def get_trap_positions(self) -> set[tuple[int, int]]:
        return set(self.traps)

    def get_switch_positions(self) -> list[dict]:
        return [{"pos": list(s["pos"]), "target": list(s["target"]), "effect": s["effect"]} for s in self.switches if not s["activated"]]

    def get_all_blocked(self) -> set[tuple[int, int]]:
        """All cells currently impassable."""
        blocked = set(self.walls)
        for d in self.doors:
            if d["locked"] and not d["open"]:
                blocked.add(tuple(d["pos"]))  # type: ignore[arg-type]
        return blocked

    # ── Step ─────────────────────────────────────────────────────────────

    def step(self, action: str) -> dict:
        """Execute one action. Returns info dict."""
        if self.done:
            return {"done": True, "success": self.success, "reason": self.failure_reason}

        dx, dy = DELTAS.get(action, (0, 0))
        nx, ny = self.pos[0] + dx, self.pos[1] + dy

        moved = False
        info: dict = {"action": action, "moved": False, "events": []}

        # Boundary / wall check
        if not self._in_bounds(nx, ny) or self._is_wall(nx, ny):
            nx, ny = self.pos[0], self.pos[1]
        else:
            # Locked door check
            door = self._locked_door_at(nx, ny)
            if door is not None:
                if self.has_key(door["color"]):
                    # Unlock
                    door["open"] = True
                    door["locked"] = False
                    self.inventory.remove(door["color"])
                    self.trace_events.append(TraceEvent(type="unlocked_door", color=door["color"], pos=[nx, ny]))
                    info["events"].append("unlocked_door")
                    moved = True
                else:
                    # Blocked
                    self.trace_events.append(TraceEvent(type="hit_locked_door", color=door["color"], pos=[nx, ny]))
                    info["events"].append("hit_locked_door")
                    nx, ny = self.pos[0], self.pos[1]
            else:
                moved = True

        # Move
        if moved or (nx == self.pos[0] and ny == self.pos[1]):
            self.pos = [nx, ny]

        # Record step
        self.trace_steps.append(TraceStep(pos=list(self.pos), action=action, inventory=list(self.inventory)))
        self.step_count += 1
        info["moved"] = moved

        # Pickup key
        key = self._key_at(self.pos[0], self.pos[1])
        if key is not None:
            key["collected"] = True
            self.inventory.append(key["color"])
            self.trace_events.append(TraceEvent(type="picked_key", color=key["color"], pos=list(self.pos)))
            info["events"].append("picked_key")

        # Activate switch
        sw = self._switch_at(self.pos[0], self.pos[1])
        if sw is not None:
            sw["activated"] = True
            self._apply_switch(sw)
            self.trace_events.append(TraceEvent(type="hit_switch", pos=list(self.pos), detail=sw["effect"]))
            info["events"].append("hit_switch")

        # Trap check
        if self._is_trap(self.pos[0], self.pos[1]):
            self.done = True
            self.success = False
            self.failure_reason = "Stepped on trap"
            self.trace_events.append(TraceEvent(type="stepped_trap", pos=list(self.pos)))
            info["events"].append("stepped_trap")
            info["done"] = True
            info["success"] = False
            return info

        # Goal check
        if self._is_goal(self.pos[0], self.pos[1]):
            self.done = True
            self.success = True
            self.trace_events.append(TraceEvent(type="reached_goal", pos=list(self.pos)))
            info["events"].append("reached_goal")
            info["done"] = True
            info["success"] = True
            return info

        # Step budget
        if self.step_count >= self.max_steps:
            self.done = True
            self.success = False
            self.failure_reason = "Exceeded step budget"
            info["done"] = True
            info["success"] = False
            return info

        info["done"] = False
        return info

    def _apply_switch(self, sw: dict) -> None:
        """Apply switch effect to its target position."""
        tx, ty = sw["target"]
        if sw["effect"] == "open":
            # Remove wall / open door at target
            self.walls.discard((tx, ty))
            for d in self.doors:
                if d["pos"] == [tx, ty]:
                    d["open"] = True
                    d["locked"] = False
        elif sw["effect"] == "close":
            self.walls.add((tx, ty))
        elif sw["effect"] == "toggle":
            if (tx, ty) in self.walls:
                self.walls.discard((tx, ty))
            else:
                self.walls.add((tx, ty))

    # ── Serialization helpers ────────────────────────────────────────────

    def to_render_dict(self) -> dict:
        """JSON-friendly dict for the web UI."""
        return {
            "width": self.width,
            "height": self.height,
            "pos": self.pos,
            "goal": self.goal,
            "walls": [list(w) for w in self.walls],
            "keys": [k for k in self.keys if not k["collected"]],
            "doors": self.doors,
            "traps": [list(t) for t in self.traps],
            "switches": self.switches,
            "inventory": self.inventory,
            "step_count": self.step_count,
            "max_steps": self.max_steps,
            "done": self.done,
            "success": self.success,
        }
