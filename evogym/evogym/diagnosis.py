"""Failure diagnosis — analyse failed traces to identify missing capabilities."""

from __future__ import annotations

from .models import Trace, Diagnosis


# ── Failure mode detection rules ─────────────────────────────────────────

def _check_key_door(trace: Trace) -> Diagnosis | None:
    """Did the agent hit a locked door without the matching key?"""
    hit_door_events = [e for e in trace.events if e.type == "hit_locked_door"]
    if not hit_door_events:
        return None
    door_colors = {e.color for e in hit_door_events}
    saw_keys = [e for e in trace.events if e.type in ("saw_key", "picked_key")]
    evidence = [f"Agent hit locked {c} door without {c} key" for c in door_colors]
    if saw_keys:
        evidence.append(f"Agent encountered keys: {[e.color for e in saw_keys]}")
    picked = [e for e in trace.events if e.type == "picked_key"]
    if not picked:
        evidence.append("Agent did not pick up any keys")
    return Diagnosis(
        failure_id=trace.level_id,
        level_id=trace.level_id,
        failure_mode="missing_key_door_reasoning",
        missing_capability="Agent must collect matching key before attempting locked door",
        evidence=evidence,
        recommended_practice_worlds=["key_door_easy", "key_door_medium", "key_door_hard_decoy"],
    )


def _check_trap(trace: Trace) -> Diagnosis | None:
    """Did the agent step on a trap?"""
    trap_events = [e for e in trace.events if e.type == "stepped_trap"]
    if not trap_events:
        return None
    return Diagnosis(
        failure_id=trace.level_id,
        level_id=trace.level_id,
        failure_mode="trap_blindness",
        missing_capability="Agent must avoid trap tiles and prefer safe paths",
        evidence=[
            f"Agent stepped on trap at {e.pos}" for e in trap_events
        ],
        recommended_practice_worlds=["trap_avoidance_easy", "trap_avoidance_medium", "trap_avoidance_hard"],
    )


def _check_switch(trace: Trace) -> Diagnosis | None:
    """Did the agent fail to activate a needed switch?"""
    # Heuristic: if level has switches and agent didn't hit any, and failed
    if trace.failure_reason == "Exceeded step budget":
        switch_hits = [e for e in trace.events if e.type == "hit_switch"]
        if not switch_hits:
            return Diagnosis(
                failure_id=trace.level_id,
                level_id=trace.level_id,
                failure_mode="missing_switch_planning",
                missing_capability="Agent must find and activate switches before attempting blocked passages",
                evidence=["Agent ran out of steps without activating any switches"],
                recommended_practice_worlds=["switch_easy", "switch_medium", "switch_hard"],
            )
    return None


def _check_backtracking(trace: Trace) -> Diagnosis | None:
    """Did the agent fail because it couldn't backtrack?"""
    if trace.failure_reason == "Exceeded step budget" and len(trace.steps) >= 20:
        # Check for repeated positions (stuck in a loop)
        positions = [tuple(s.pos) for s in trace.steps]
        unique = set(positions)
        if len(unique) < len(positions) * 0.5:
            return Diagnosis(
                failure_id=trace.level_id,
                level_id=trace.level_id,
                failure_mode="poor_backtracking",
                missing_capability="Agent must backtrack from dead ends and re-explore",
                evidence=[
                    f"Agent visited only {len(unique)} unique positions in {len(positions)} steps",
                    "Agent appears stuck in a loop",
                ],
                recommended_practice_worlds=["backtrack_easy", "backtrack_medium", "backtrack_hard"],
            )
    return None


def _check_decoy(trace: Trace) -> Diagnosis | None:
    """Did the agent pick up a wrong-color key (decoy)?"""
    picked = [e for e in trace.events if e.type == "picked_key"]
    hit_door = [e for e in trace.events if e.type == "hit_locked_door"]
    if picked and hit_door:
        picked_colors = {e.color for e in picked}
        door_colors = {e.color for e in hit_door}
        wrong = picked_colors - door_colors
        if wrong:
            return Diagnosis(
                failure_id=trace.level_id,
                level_id=trace.level_id,
                failure_mode="decoy_overfitting",
                missing_capability="Agent must not pick up keys that do not match required doors",
                evidence=[
                    f"Agent picked up decoy key(s): {list(wrong)}",
                    f"Required door colors: {list(door_colors)}",
                ],
                recommended_practice_worlds=["decoy_easy", "decoy_medium", "decoy_hard"],
            )
    return None


# ── Public API ───────────────────────────────────────────────────────────

DETECTORS = [_check_key_door, _check_trap, _check_switch, _check_backtracking, _check_decoy]


def diagnose_trace(trace: Trace) -> list[Diagnosis]:
    """Run all failure detectors on a single trace. Returns list of diagnoses."""
    if trace.success:
        return []
    results: list[Diagnosis] = []
    for detector in DETECTORS:
        d = detector(trace)
        if d is not None:
            d.source = "mock"
            results.append(d)
    # If no specific detector fired, generic
    if not results:
        results.append(Diagnosis(
            failure_id=trace.level_id,
            level_id=trace.level_id,
            failure_mode="unknown_failure",
            missing_capability="Agent failed for unidentified reason",
            evidence=[trace.failure_reason or "Unknown"],
            recommended_practice_worlds=[],
        ))
    return results


def diagnose_traces(traces: list[Trace]) -> list[Diagnosis]:
    """Diagnose all failed traces. De-duplicate by failure mode."""
    seen_modes: set[str] = set()
    all_diags: list[Diagnosis] = []
    for t in traces:
        for d in diagnose_trace(t):
            if d.failure_mode not in seen_modes:
                seen_modes.add(d.failure_mode)
                all_diags.append(d)
    return all_diags
