def get_blocked_cells(state) -> set[tuple[int, int]]:
    blocked = set(state.walls)
    for door in state.get_door_positions():
        if door["color"] not in state.inventory:
            blocked.add(tuple(door["pos"]))
    return blocked

def get_planning_targets(state) -> list[tuple[int, int]]:
    targets = []
    key_positions = state.get_key_positions()
    switch_positions = state.get_switch_positions()
    
    # Find the nearest key or switch
    if key_positions:
        min_distance = float('inf')
        nearest_object = None
        for key in key_positions:
            distance = abs(state.pos[0] - key["pos"][0]) + abs(state.pos[1] - key["pos"][1])
            if distance < min_distance:
                min_distance = distance
                nearest_object = key
        targets.append(tuple(nearest_object["pos"]))
    elif switch_positions:
        min_distance = float('inf')
        nearest_switch = None
        for switch in switch_positions:
            distance = abs(state.pos[0] - switch["pos"][0]) + abs(state.pos[1] - switch["pos"][1])
            if distance < min_distance:
                min_distance = distance
                nearest_switch = switch
        targets.append(tuple(nearest_switch["target"]))
    else:
        targets.append(tuple(state.goal))
    
    return targets