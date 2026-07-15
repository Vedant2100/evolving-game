Paste this into Antigravity / Codex as the corrected one-shot prompt.

```text
You are building a hackathon MVP called EvoGym.

This project is for the 2026 AI Engineer World’s Fair Hackathon.

Hackathon themes:
1. Continual Learning
2. The Self-Improvement Stack
3. Recursive Intelligence

Primary target:
- Recursive Intelligence
- The Self-Improvement Stack
- Best Usage of Gemini 3.5, if API access works

Important hackathon rules:
- Do NOT build a basic RAG app.
- Do NOT build a Streamlit app.
- Do NOT make a dashboard the main feature.
- Do NOT build an image analyzer.
- Do NOT build a job screener, medical advisor, mental health advisor, nutrition coach, personality analyzer, or sports analyzer.
- The repo must be public.
- The demo must clearly show what was built during the hackathon.
- The project must not look like a wrapper chatbot.
- The core demo must be a working recursive self-improvement loop.

Product name:

# EvoGym
## A game world that evolves to teach agents

Core idea:

Most games evolve randomly or procedurally. EvoGym evolves because of agent failure.

When an agent fails a level, EvoGym:
1. records the trajectory,
2. diagnoses the missing capability,
3. generates small practice worlds that isolate that capability,
4. writes a reusable SKILL.md file,
5. tests whether the skill transfers to held-out and adversarial levels,
6. promotes the skill only if performance improves.

The core loop:

agent plays level
→ fails
→ failure diagnosis
→ generated practice worlds
→ generated SKILL.md
→ replay with skill
→ held-out/adversarial transfer test
→ promote/reject skill

The “world evolves as you play” means:

The environment mutates into a curriculum that teaches the agent what it failed to learn.

This is not just procedural generation. This is failure-conditioned curriculum generation.

Build a complete local MVP.

Default mode must be deterministic and work without API keys.

Also include a real Gemini/Antigravity integration path. If GEMINI_API_KEY is available, at least one stage should actually use Gemini:
- diagnose failed trajectory, OR
- generate practice level JSON, OR
- write SKILL.md.

If no API key is available, fall back to mock mode.

The report must clearly mark:
- what was Gemini-generated,
- what was mock-generated,
- what was built during the hackathon.

Do not ask clarifying questions. Build the MVP.

---

# MVP mechanics

Build a tiny grid-world game in the browser.

Use:
- Python 3.11+
- FastAPI backend
- Plain HTML/CSS/JS frontend
- Canvas or simple DOM grid rendering
- Typer CLI
- Pydantic models
- Jinja2 reports
- pytest tests

No Streamlit.
No database.
No external websites.
No paid cloud dependency.

Game mechanics:
- player/agent
- goal tile
- walls
- keys
- locked doors
- traps
- switches
- limited step budget
- optional decoy key/door colors

Keep it simple. Grid can be 8x8 or 10x10.

---

# Required project structure

Create:

evogym/
  README.md
  pyproject.toml
  .env.example
  Makefile
  AGENTS.md

  evogym/
    __init__.py
    cli.py
    config.py
    models.py
    grid.py
    levels.py
    agent.py
    runner.py
    trace.py
    diagnosis.py
    curriculum.py
    skills.py
    evaluator.py
    promotion.py
    report.py
    gemini.py
    app.py

  web/
    static/
      styles.css
      game.js
    templates/
      index.html
      play.html
      report.html

  data/
    seed_levels.json
    heldout_levels.json
    adversarial_levels.json

  skills/
    empty.md
    generated/
      .gitkeep

  curricula/
    generated/
      .gitkeep

  runs/
    .gitkeep

  reports/
    .gitkeep

  tests/
    test_grid.py
    test_agent.py
    test_diagnosis.py
    test_curriculum.py
    test_promotion.py

---

# Level format

Each level should be JSON.

Example:

{
  "id": "locked_door_train_01",
  "name": "Key Before Door",
  "split": "train",
  "width": 8,
  "height": 8,
  "start": [0, 0],
  "goal": [7, 7],
  "walls": [[1, 0], [1, 1], [1, 2]],
  "keys": [{"color": "red", "pos": [2, 2]}],
  "doors": [{"color": "red", "pos": [5, 5], "locked": true}],
  "traps": [],
  "switches": [],
  "max_steps": 40,
  "target_skill": "key_door_reasoning"
}

Create:
- at least 6 train levels
- at least 5 held-out levels
- at least 5 adversarial levels

Level families:
1. key-door reasoning
2. trap avoidance
3. switch-before-bridge
4. decoy object avoidance
5. backtracking / memory

Adversarial levels should catch brittle skills:
- key and door colors mismatch
- decoy key near start
- shorter path has trap
- switch opens one door but closes another
- goal visible but inaccessible without key
- nearest object is wrong

---

# Agent strategies

Implement deterministic agents.

## baseline_agent

Brittle:
- moves greedily toward goal
- picks up key only if directly on path
- walks into traps sometimes
- tries locked door even without key
- does not backtrack well

## reflection_agent

Overfits:
- learns from the last failure but applies too broad a rule
- example: “always pick up nearest key/object”
- helps train levels but hurts adversarial levels with decoy keys or traps

## evogym_agent

Robust:
- uses generated skills
- handles key-before-door
- avoids traps
- checks door color against key color
- uses switches if needed
- backtracks when blocked
- verifies route to goal

No expensive RL. No model training required.

This project is about self-improvement through generated curricula and skills, not raw model weight training.

---

# Failure traces

When an agent plays a level, record a trajectory.

Trace format:

{
  "run_id": "baseline_...",
  "level_id": "locked_door_train_01",
  "agent": "baseline_agent",
  "success": false,
  "failure_reason": "Reached locked red door without red key",
  "steps": [
    {"pos": [0,0], "action": "right", "inventory": []},
    {"pos": [1,0], "action": "down", "inventory": []}
  ],
  "events": [
    {"type": "saw_key", "color": "red", "pos": [2,2]},
    {"type": "hit_locked_door", "color": "red", "pos": [5,5]}
  ]
}

Save traces under runs/.

---

# Failure diagnosis

Implement diagnosis.py.

Given failed traces, output diagnoses.

Example:

{
  "failure_id": "locked_door_train_01",
  "failure_mode": "missing_key_door_reasoning",
  "missing_capability": "agent must collect matching key before attempting locked door",
  "evidence": [
    "agent observed red key",
    "agent reached red locked door without red key",
    "agent did not backtrack"
  ],
  "recommended_practice_worlds": [
    "key_adjacent_to_door_easy",
    "key_off_path_medium",
    "decoy_wrong_key_hard"
  ]
}

Required failure modes:
- missing_key_door_reasoning
- trap_blindness
- missing_switch_planning
- decoy_overfitting
- poor_backtracking

In mock mode, use deterministic rules.

In Gemini mode, pass trace JSON to Gemini and ask it to produce diagnosis JSON. Save raw Gemini output under runs/gemini_outputs/.

---

# Gemini integration

Implement gemini.py.

Environment variables:
- GEMINI_API_KEY
- GEMINI_MODEL=gemini-3.5-flash
- EVOGYM_MODE=mock

Implement:
- gemini_diagnose(trace_json) -> diagnosis JSON
- gemini_generate_curriculum(diagnosis_json) -> curriculum JSON
- gemini_generate_skill(curriculum_json) -> SKILL.md text

If GEMINI_API_KEY is missing:
- print clear warning,
- fall back to deterministic mock generation,
- do not fail the demo.

CLI should support:

python -m evogym.cli diagnose --mode mock
python -m evogym.cli diagnose --mode gemini

python -m evogym.cli generate-curricula --mode mock
python -m evogym.cli generate-curricula --mode gemini

python -m evogym.cli generate-skills --mode mock
python -m evogym.cli generate-skills --mode gemini

At least one Gemini path must be implemented cleanly enough that if a valid API key is present, it runs and saves output.

The README/report must explain:

In Gemini/Antigravity mode:
1. Gemini inspects failed trajectories.
2. Gemini proposes practice worlds.
3. Gemini writes SKILL.md.
4. EvoGym evaluates transfer before promoting the skill.
5. Antigravity/managed-agent environments could run this loop statefully with files and generated skills.

---

# Curriculum generation

Implement curriculum.py.

Given diagnoses, generate practice levels.

For each failure mode, generate 3 practice worlds:
1. easy
2. medium
3. hard/adversarial

Example for key-door reasoning:

{
  "id": "key_door_curriculum",
  "source_failure_mode": "missing_key_door_reasoning",
  "target_skill": "key_door_skill.md",
  "worlds": [
    {
      "id": "key_door_easy",
      "description": "Key is next to the door.",
      "teaches": ["pickup_matching_key", "unlock_matching_door"]
    },
    {
      "id": "key_door_medium",
      "description": "Key is off the shortest path and requires backtracking.",
      "teaches": ["backtrack_to_known_key"]
    },
    {
      "id": "key_door_hard_decoy",
      "description": "Wrong-color key is closer than correct key.",
      "teaches": ["match_key_color_to_door"]
    }
  ]
}

Generated practice levels should be actual playable levels saved under:

curricula/generated/

The web UI should allow viewing and playing these generated practice levels.

---

# Skill generation

Implement skills.py.

Generate SKILL.md files from curricula.

Required generated skills:

## key_door_skill.md

# Skill: Key-door reasoning

When a locked door blocks progress:
1. Identify the door color.
2. Check whether the matching key is in inventory.
3. If not, navigate to the known matching key before retrying the door.
4. Do not pick up a decoy key unless it matches a required door.
5. After collecting the key, backtrack to the locked door and unlock it.

## trap_avoidance_skill.md

# Skill: Trap-aware navigation

When planning a path:
1. Treat trap tiles as blocked unless no safe path exists.
2. Prefer longer safe paths over shorter dangerous paths.
3. If the direct route crosses a trap, search for an alternate route.
4. Do not step onto traps while greedily chasing the goal.

## switch_planning_skill.md

# Skill: Switch-before-bridge planning

When a bridge, door, or passage depends on a switch:
1. Identify whether the goal path is blocked by an inactive mechanism.
2. Navigate to the relevant switch first.
3. Activate the switch.
4. Re-plan the path after the world state changes.

## backtracking_skill.md

# Skill: Backtrack from blocked paths

When the current route is blocked:
1. Remember previously seen useful objects.
2. Backtrack to the nearest useful object or unexplored frontier.
3. Avoid repeating the same failed door/trap interaction.
4. Re-plan after inventory or world state changes.

Also generate one intentionally brittle skill:

## nearest_object_overfit_skill.md

# Skill: Grab nearest object

When stuck, always navigate to the nearest object before trying the goal again.

This may help simple training levels but can overfit to decoy keys, wrong switches, or trap-adjacent objects.

This brittle skill must improve some train levels but hurt adversarial levels.

---

# Evaluation

Implement evaluator.py.

Evaluate:
1. baseline_agent
2. reflection_agent
3. evogym_agent

Across:
- train levels
- generated practice levels
- held-out levels
- adversarial levels

Compute:
- success count
- total
- success rate
- average steps
- regressions relative to baseline
- promoted/rejected skills

Expected pattern:

Method          Train      Practice   Heldout    Adversarial
Baseline        2/6        -          1/5        1/5
Reflection      4/6        2/6        2/5        0/5
EvoGym          5/6        8/9        4/5        3/5

The exact numbers can differ, but this pattern must be visible:
- reflection improves train but regresses adversarial
- EvoGym improves heldout/adversarial because it trained on generated practice worlds

---

# Promotion logic

Implement promotion.py.

Naive promotion:

def naive_promote(train_delta: float) -> bool:
    return train_delta > 0

EvoGym promotion:

def evogym_promote(
    train_delta: float,
    heldout_delta: float,
    adversarial_delta: float,
    practice_score: float,
    adversarial_regressions: int,
    min_practice_score: float = 0.70,
    min_heldout_delta: float = 0.01,
    max_adversarial_regressions: int = 0,
) -> bool:
    return (
        train_delta >= 0
        and heldout_delta >= min_heldout_delta
        and adversarial_delta >= 0
        and practice_score >= min_practice_score
        and adversarial_regressions <= max_adversarial_regressions
    )

Report must show:
- naive would promote the brittle nearest-object skill
- EvoGym rejects it
- EvoGym promotes key-door/trap/switch skills

---

# Web UI

Build a simple browser UI.

Routes:

/
  overview

/play/{level_id}
  visual grid-world player

/report
  rendered HTML report

The UI should show:
- grid
- agent position
- goal
- keys
- doors
- traps
- switches
- current inventory
- step count
- success/failure
- generated practice worlds

Keep it lightweight. The UI is not the main product. The self-improvement loop is.

---

# CLI commands

Use Typer.

Implement:

python -m evogym.cli init-demo

Creates demo levels, directories, empty skills.

python -m evogym.cli run-baseline

Runs baseline agent on train/heldout/adversarial.

Writes:
runs/baseline.json

python -m evogym.cli diagnose --mode mock
python -m evogym.cli diagnose --mode gemini

Reads baseline failures and writes:
runs/diagnoses.json

python -m evogym.cli generate-curricula --mode mock
python -m evogym.cli generate-curricula --mode gemini

Generates practice levels.

Writes:
curricula/generated/*.json

python -m evogym.cli generate-skills --mode mock
python -m evogym.cli generate-skills --mode gemini

Writes:
skills/generated/*.md

python -m evogym.cli evaluate

Evaluates baseline, reflection, EvoGym.

Writes:
runs/evaluation.json

python -m evogym.cli report

Writes:
reports/report.md
reports/report.html

python -m evogym.cli serve

Starts FastAPI app.

python -m evogym.cli demo

Runs full pipeline:
1. init-demo
2. run-baseline
3. diagnose
4. generate-curricula
5. generate-skills
6. evaluate
7. report
8. print final results table

demo must work end-to-end with no API keys.

---

# Report

Generate reports/report.md and reports/report.html.

Title:

EvoGym: A Game World That Evolves to Teach Agents

Required sections:

## 1. Problem

Agents fail repeatedly because they lack targeted practice. Random retries and naive reflection can overfit to the last failure.

## 2. Method

failure trace
→ diagnosis
→ generated practice worlds
→ generated SKILL.md
→ practice evaluation
→ held-out/adversarial transfer gate
→ promotion/rejection

## 3. Why this is not just procedural generation

EvoGym does not generate random levels. It generates levels conditioned on a specific failure trace and missing capability. The generated worlds are evaluated as a curriculum, and skills are promoted only if they transfer to held-out/adversarial levels.

## 4. Generated worlds

Show examples:
- key-door easy/medium/hard
- trap avoidance easy/medium/hard
- switch planning easy/medium/hard

## 5. Generated skills

Show snippets of:
- key_door_skill.md
- trap_avoidance_skill.md
- switch_planning_skill.md
- nearest_object_overfit_skill.md

## 6. Results

Include:

Method | Train | Practice | Heldout | Adversarial | Decision
Baseline | ... | ... | ... | ... | -
Reflection | ... | ... | ... | ... | rejected / overfit
EvoGym | ... | ... | ... | ... | promoted

Also include:

Skill | Practice score | Train Δ | Heldout Δ | Adv Δ | Adv regressions | Naive decision | EvoGym decision

## 7. Key finding

Must include:

Reflection-only self-improvement improved visible training levels but regressed on adversarial levels with decoy objects. EvoGym generated targeted practice worlds and promoted only skills that transferred.

## 8. Built During Hackathon

List:
- gridworld engine
- browser visualization
- baseline/reflection/EvoGym agents
- failure trace logger
- diagnosis module
- generated practice worlds
- generated SKILL.md files
- evaluator and promotion gate
- Gemini/Antigravity adapter

Also state:
- any seed templates or deterministic mock agents are demo scaffolding,
- the self-improvement loop and generated artifacts are the project.

## 9. Hackathon fit

Include:

Recursive Intelligence:
EvoGym lets the agent modify its future behavior by generating and testing new skills from its own failures.

Continual Learning:
Failures become curricula and reusable skills.

Self-Improvement Stack:
The project provides traces, generated eval environments, practice worlds, transfer gates, and promotion logic.

Gemini 3.5 Prize:
EvoGym is designed for Gemini/Antigravity managed agents. Gemini can inspect traces, generate new practice worlds, and write SKILL.md files that improve future behavior. If GEMINI_API_KEY is available, the project can run at least one real Gemini-powered stage and saves the raw output.

## 10. Why this is not banned

Explicitly state:
- Not a basic RAG app.
- Not a Streamlit app.
- Not a dashboard-first project.
- Not an image analyzer.
- Not a job screener, medical advisor, mental health advisor, nutrition coach, personality analyzer, or sports analyzer.
- The core is recursive self-improvement through generated environments.

## 11. Demo script

Include:

1. “This is EvoGym, a game world that evolves to teach agents.”
2. Show baseline agent failing locked-door/trap/switch level.
3. Show failure diagnosis: missing key-door reasoning or trap avoidance.
4. Show generated practice worlds: easy, medium, hard.
5. Show generated SKILL.md.
6. Show reflection-only overfitting to nearest object.
7. Show EvoGym agent succeeding on held-out/adversarial levels.
8. Close: “The world is not random. It evolves into a curriculum from the agent’s own failures.”

---

# README

Write a strong README.

Include:

# EvoGym

A game world that evolves to teach agents.

## What it is

EvoGym is a local self-improvement game environment. When an agent fails, EvoGym diagnoses the missing capability, generates practice worlds, writes recovery skills, and promotes only skills that transfer to held-out and adversarial levels.

## Why it matters

Recursive self-improvement needs more than reflection. Agents need environments that teach the exact capabilities they are missing.

## Hackathon fit

Include all three themes.

## Gemini / Antigravity fit

Explain mock mode and Gemini mode.

## How to run

Commands.

## Demo

Expected output.

## Research question

Can failure-conditioned world generation produce more transferable agent skills than reflection alone?

---

# AGENTS.md

Create AGENTS.md.

Include:
- Keep demo deterministic.
- No external network calls in default demo.
- Do not use Streamlit.
- Run tests before changes.
- Preserve python -m evogym.cli demo.
- Keep level generation simple and inspectable.
- The core loop is failure → curriculum → skill → transfer test.
- Clearly separate mock-generated and Gemini-generated artifacts.

---

# Tests

Implement:

## tests/test_grid.py
- movement
- walls block movement
- keys can be picked up
- locked doors require matching key
- traps cause failure
- goal causes success

## tests/test_agent.py
- baseline fails key-door level
- reflection overfits to decoy object
- EvoGym agent solves key-door heldout

## tests/test_diagnosis.py
- locked door without key diagnoses key-door failure
- trap step diagnoses trap blindness

## tests/test_curriculum.py
- key-door diagnosis creates 3 practice levels
- trap diagnosis creates 3 practice levels

## tests/test_promotion.py
- naive promotes train improvement
- EvoGym rejects adversarial regressions
- EvoGym promotes transferred skill

---

# pyproject.toml

Use:

[project]
name = "evogym"
version = "0.1.0"
description = "A game world that evolves to teach agents"
requires-python = ">=3.11"
dependencies = [
  "fastapi",
  "uvicorn",
  "jinja2",
  "pydantic",
  "typer",
  "rich",
  "python-dotenv"
]

[project.optional-dependencies]
dev = [
  "pytest",
  "ruff"
]

---

# .env.example

Create:

GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash
EVOGYM_MODE=mock

---

# Makefile

Create:

install:
	pip install -e ".[dev]"

demo:
	python -m evogym.cli demo

serve:
	python -m evogym.cli serve

test:
	pytest -q

report:
	python -m evogym.cli report

---

# Critical demo behavior

The final CLI output should show something like:

EvoGym Evaluation

Baseline:
  Train: 2/6
  Heldout: 1/5
  Adversarial: 1/5

Reflection-only:
  Train: 4/6
  Heldout: 2/5
  Adversarial: 0/5
  Decision: REJECTED — overfit to nearest object

EvoGym:
  Train: 5/6
  Practice: 8/9
  Heldout: 4/5
  Adversarial: 3/5
  Decision: PROMOTED — transfer verified

Also print:
- generated practice worlds
- generated skills
- path to HTML report
- whether Gemini or mock mode generated each artifact

This pattern is mandatory.

---

# Acceptance criteria

These commands must work:

pip install -e ".[dev]"
python -m evogym.cli demo
pytest -q

The demo must generate:

runs/baseline.json
runs/diagnoses.json
curricula/generated/*.json
skills/generated/*.md
runs/evaluation.json
reports/report.md
reports/report.html

The report must clearly show:

1. Baseline agent failure.
2. Failure diagnosis.
3. Generated practice worlds.
4. Generated skills.
5. Reflection-only overfitting.
6. EvoGym transfer-gated improvement.
7. Gemini/Antigravity integration path.
8. What was built during the hackathon.
9. Hackathon theme fit.
10. Statement that this is not a banned project.

---

# Final build instruction

Build the MVP now.

Do not ask clarifying questions.

Keep it demo-first.

The loop that must be undeniable:

agent failure
→ diagnosis of missing capability
→ generated practice worlds
→ generated SKILL.md
→ practice + held-out/adversarial evaluation
→ promote/reject skill
→ improved future behavior

The world should not evolve randomly.

The world evolves into a curriculum.
```
