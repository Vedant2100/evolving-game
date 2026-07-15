# Skill: Switch Planning

## Overview
This skill teaches an agent how to plan and execute a route to activate switches in various grid-world environments, ensuring that the agent can navigate through obstacles and open paths by strategically activating switches.

## Step-by-Step Instructions

1. **Identify the Goal**: Determine your target position (goal) within the grid world.
2. **Locate Switches**: Find all switch positions on the map. Each switch has a specific target position that it opens when activated.
3. **Plan the Route**:
   - For each switch, determine if activating it will help you reach or clear obstacles to your goal.
   - Prioritize switches based on their proximity to obstacles and their targets.
4. **Activate Switches in Order**: If multiple switches are required, activate them in the correct order to ensure all necessary paths are opened before proceeding.
5. **Navigate Through Open Paths**: Once all necessary paths are open, navigate through the grid world to reach your goal.

## When to Apply

- This skill is applicable when you encounter obstacles that can be cleared by activating switches.
- It is particularly useful in levels where the direct path to the goal is blocked or requires multiple steps of switch activation.

## Transfer Criteria

To successfully transfer this skill, an agent must:
1. **Identify Switches**: Recognize and locate all switches on the grid world map.
2. **Plan Routes Efficiently**: Develop a strategy for activating switches that optimizes pathfinding to the goal.
3. **Execute Plans Accurately**: Follow through with the planned sequence of switch activations without deviation, ensuring all necessary paths are opened before proceeding.

By mastering this skill, agents will be able to navigate complex grid-world environments more effectively by leveraging strategic switch activation.