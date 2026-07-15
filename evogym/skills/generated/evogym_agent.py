def get_blocked_cells(state) -> set[tuple[int, int]]:
    blocked = set(state.walls)
    for door in state.get_door_positions():
        if door["color"] not in state.inventory:
            blocked.add(tuple(door["pos"]))
    return blocked

def get_planning_targets(state) -> list[tuple[int, int]]:
    targets = []
    # Identify switch positions and add them to the target list
    for switch in state.get_switch_positions():
        targets.append(tuple(switch["pos"]))
    
    door_colors = {d["color"] for d in state.get_door_positions()}
    key_positions = state.get_key_positions()
    
    # Filter keys that match locked doors and avoid traps
    for key in key_positions:
        if key["color"] in door_colors:
            key_pos = tuple(key["pos"])
            adjacent_traps = {tuple(t) for t in state.get_trap_positions() if abs(key_pos[0] - t[0]) + abs(key_pos[1] - t[1]) == 1}
            if len(adjacent_traps) < 2:
                targets.append(key_pos)
    
    # Add the goal position to the end of the target list
    targets.append(tuple(state.goal))
    return targets