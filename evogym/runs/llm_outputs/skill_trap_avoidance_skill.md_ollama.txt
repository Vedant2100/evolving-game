# Skill: Trap Avoidance

## Overview
This skill teaches an agent how to navigate a grid-world environment while avoiding traps that can lead to failure. The curriculum progresses from simple scenarios with single or multiple traps, to more complex situations where precise navigation is required.

## Step-by-Step Instructions

1. **Initialize Environment**: Start the game in the designated level.
2. **Identify Traps**:
   - Scan your immediate surroundings for any visible traps.
3. **Plan a Safe Path**:
   - If there are no traps, proceed directly towards the goal.
   - If a trap is detected, identify an alternative path that avoids it.
4. **Execute Path**:
   - Move to the next safe position on your planned path.
5. **Check for Traps Continuously**: As you move, continuously scan for any new or previously unobserved traps.
6. **Adjust Path if Necessary**: If a trap is encountered during movement, adjust your path immediately and continue moving towards the goal.

## When to Apply

- **During Movement**: Whenever an agent moves from one cell to another in the grid-world environment.
- **Upon Entering New Areas**: Before starting any new segment of the journey, especially when entering areas with known or potential traps.
- **After Detecting a Trap**: Immediately after detecting a trap, to ensure safe navigation.

## Transfer Criteria

To successfully transfer this skill from one level to another:

1. **Detection Accuracy**: The agent must accurately detect and avoid all traps in the environment without any failures.
2. **Path Planning Efficiency**: The agent should be able to quickly identify and plan an alternative path when a trap is detected, minimizing unnecessary backtracking or movement.
3. **Continuous Monitoring**: The agent must continuously monitor its surroundings for new traps while moving, ensuring no unexpected encounters.

By meeting these criteria in each level of the curriculum, the agent will develop robust skills in trap avoidance that can be applied to more complex and varied environments.