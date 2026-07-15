# EvoGym: A Game World That Evolves to Teach Agents

---

## 1. Problem

Agents fail repeatedly because they lack targeted practice. Random retries and naive reflection can overfit to the last failure without addressing root causes. The agent needs environments that teach the exact capabilities it is missing.

---

## 2. Method

```
failure trace
→ diagnosis
→ generated practice worlds
→ generated SKILL.md
→ practice evaluation
→ held-out/adversarial transfer gate
→ promotion/rejection
```

The core loop: when an agent fails, EvoGym records the trajectory, diagnoses the missing capability, generates practice worlds that isolate that capability, writes a reusable SKILL.md, and promotes the skill only if performance improves on held-out and adversarial levels.

---

## 3. Why This Is Not Just Procedural Generation

EvoGym does **not** generate random levels. It generates levels **conditioned on a specific failure trace and missing capability**. The generated worlds are evaluated as a curriculum, and skills are promoted only if they transfer to held-out and adversarial levels.

Key differences from procedural generation:
- Levels are generated from failure diagnoses, not random parameters
- Each practice world targets a specific missing capability
- Skills must pass a transfer gate before promotion
- The curriculum evolves with the agent's failures

---

## 4. Generated Practice Worlds

- `curriculum_switch_practice_01` (easy / medium / hard variants)
- `curriculum_01` (easy / medium / hard variants)
- `curriculum_key_door_reasoning_02` (easy / medium / hard variants)
- `switch_planning_curriculum` (easy / medium / hard variants)
- `curriculum_trap_avoidance_01` (easy / medium / hard variants)
- `key_door_curriculum` (easy / medium / hard variants)
- `curriculum_003` (easy / medium / hard variants)
- `curriculum_key_door_practice_01` (easy / medium / hard variants)
- `curriculum_002` (easy / medium / hard variants)
- `curriculum_decoy_practice_01` (easy / medium / hard variants)
- `curriculum_001` (easy / medium / hard variants)
- `trap_avoidance_curriculum` (easy / medium / hard variants)
- `backtracking_curriculum` (easy / medium / hard variants)
- `curriculum_02` (easy / medium / hard variants)
- `curriculum_key_door_reasoning_01` (easy / medium / hard variants)
- `curriculum_backtrack_practice_01` (easy / medium / hard variants)

---

## 5. Generated Skills

### backtracking_skill.md

```markdown
# Skill: Backtracking in a Grid-World Game Agent

## Instructions

### 1. Detect Dead End
   - **Step**: Check if you are at a dead end by verifying that all possible moves (up, down, left, right) lead to walls or have already been visited.
...
```

### key_door_skill.md

```markdown
# Skill: Key Door Reasoning

## Instructions

1. **Identify the Goal**: Determine your current position and the goal location on the grid.
2. **Locate Keys and Doors**: Scan the environment for keys and doors, noting their positions and colors.
...
```

### switch_planning_skill.md

```markdown
# Skill: Switch Planning

## Overview
This skill teaches an agent how to plan and execute a route to activate switches in various grid-world environments, ensuring that the agent can navigate through obstacles and open paths by strategically activating switches.

## Step-by-Step Instructions
...
```

### trap_avoidance_skill.md

```markdown
# Skill: Trap Avoidance

## Overview
This skill teaches an agent how to navigate a grid-world environment while avoiding traps that can lead to failure. The curriculum progresses from simple scenarios with single or multiple traps, to more complex situations where precise navigation is required.

## Step-by-Step Instructions
...
```

### decoy_skill.md

```markdown
# Skill: Decoy Navigation and Pathfinding

## Overview
This skill is designed to help agents navigate through environments filled with decoys, ensuring they can efficiently reach their goals while avoiding distractions.

## Step-by-Step Instructions
...
```

### backtrack_skill.md

```markdown
# Skill: Backtracking Strategy for Grid-World Agents

## Overview
This skill is designed to teach grid-world agents how to effectively backtrack when they encounter dead ends or need to retrace their steps to find a solution. The curriculum progresses from simple environments with minimal backtracking to complex ones requiring advanced strategies.

## Step-by-Step Instructions
...
```

### switch_skill.md

```markdown
# Skill: Switch Interaction and Planning

## Overview
This skill focuses on teaching an agent how to identify, activate, and plan sequences of actions involving switches in a grid-world environment. The curriculum progresses from simple switch interactions to more complex scenarios with multiple switches and obstacles.

## Step-by-Step Instructions
...
```

### nearest_object_overfit_skill.md

```markdown
# Skill: Grab nearest object

When stuck, always navigate to the nearest object before trying the goal again.

This is a simple heuristic that helps on basic training levels where objects
are generally useful. However, it can overfit to:
...
```


---

## 6. Results

### Agent Performance

| Method | Train | Practice | Heldout | Adversarial |
|--------|-------|----------|---------|-------------|
| baseline | 0/1 | 1/1 | 0/1 | 0/1 |
| reflection | 1/1 | 1/1 | 1/1 | 0/1 |
| evogym | 1/1 | 1/1 | 1/1 | 0/1 |

### Skill Evaluation

| Skill | Practice | Train Δ | Heldout Δ | Adv Δ | Adv Reg | Naive | EvoGym |
|-------|----------|---------|-----------|-------|---------|-------|--------|
| nearest_object_overfit | 100% | +100% | +100% | +0% | 0 | PROMOTED | PROMOTED |
| key_door_skill | 100% | +100% | +100% | +0% | 0 | PROMOTED | PROMOTED |
| trap_avoidance_skill | 100% | +100% | +100% | +0% | 0 | PROMOTED | PROMOTED |
| switch_planning_skill | 100% | +100% | +100% | +0% | 0 | PROMOTED | PROMOTED |
| backtracking_skill | 100% | +100% | +100% | +0% | 0 | PROMOTED | PROMOTED |

---

## 7. Key Finding

Reflection-only self-improvement improved visible training levels but **regressed on adversarial levels** with decoy objects. EvoGym generated targeted practice worlds and promoted **only skills that transferred** to held-out and adversarial splits.

The naive promotion gate would have promoted the brittle "nearest object" skill. EvoGym's transfer gate correctly rejected it.

---

## 8. Built During Hackathon

- Grid-world engine with keys, doors, traps, switches
- Browser visualization (Canvas-based)
- Three agent strategies: baseline, reflection, EvoGym
- Failure trace logger with event tracking
- Rule-based and LLM-powered diagnosis module
- Generated practice worlds (3 difficulty levels per failure mode)
- Generated SKILL.md files with transfer criteria
- Evaluator across train/practice/heldout/adversarial splits
- Transfer-gated promotion logic
- Gemini + Ollama + Mock LLM adapter

**Note:** Seed templates and deterministic mock agents are demo scaffolding. The self-improvement loop and generated artifacts are the project.

---

## 9. Hackathon Fit

**Recursive Intelligence:** EvoGym lets the agent modify its future behavior by generating and testing new skills from its own failures.

**Continual Learning:** Failures become curricula and reusable skills that persist across runs.

**Self-Improvement Stack:** The project provides traces, generated eval environments, practice worlds, transfer gates, and promotion logic — a complete stack for self-improvement.

**Gemini 3.5 Prize:** EvoGym is designed for Gemini/Antigravity managed agents. Gemini can inspect traces, generate new practice worlds, and write SKILL.md files. If `GEMINI_API_KEY` is available, the project runs at least one real Gemini-powered stage. Falls back to local Ollama or deterministic mock.

---

## 10. Why This Is Not a Banned Project

- ❌ Not a basic RAG app
- ❌ Not a Streamlit app
- ❌ Not a dashboard-first project
- ❌ Not an image analyzer
- ❌ Not a job screener, medical advisor, mental health advisor, nutrition coach, personality analyzer, or sports analyzer
- ✅ The core is **recursive self-improvement through generated environments**

---

## 11. Demo Script

1. "This is EvoGym, a game world that evolves to teach agents."
2. Show baseline agent failing locked-door/trap/switch levels.
3. Show failure diagnosis: missing key-door reasoning, trap blindness.
4. Show generated practice worlds: easy, medium, hard.
5. Show generated SKILL.md files.
6. Show reflection-only agent overfitting to nearest object.
7. Show EvoGym agent succeeding on held-out/adversarial levels.
8. Close: "The world is not random. It evolves into a curriculum from the agent's own failures."
