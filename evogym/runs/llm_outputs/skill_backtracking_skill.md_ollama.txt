# Skill: Backtracking in a Grid-World Game Agent

## Instructions

### 1. Detect Dead End
   - **Step**: Check if you are at a dead end by verifying that all possible moves (up, down, left, right) lead to walls or have already been visited.
   - **Action**: If a dead end is detected, proceed to the next step.

### 2. Backtrack
   - **Step**: Move back one step in the direction you came from until you find an unvisited path or reach the start position.
   - **Action**: Turn around and move in the opposite direction of your last move.

## When to Apply

- This skill should be applied when the agent detects that it is at a dead end, meaning all possible moves lead to walls or have already been visited. It is particularly useful in scenarios where the agent needs to explore different paths to find a solution.

## Transfer Criteria

- The agent successfully applies backtracking by detecting a dead end and moving back one step until an unvisited path is found.
- The agent should be able to navigate through multiple levels with varying complexities, including more complex mazes that require multiple backtracks.
- The agent demonstrates the ability to use this skill in conjunction with other skills such as key collection and door unlocking.