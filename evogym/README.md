# EvoGym

**A game world that evolves to teach agents.**

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![Hackathon](https://img.shields.io/badge/AI%20Engineer-World%27s%20Fair%202026-purple)

---

## What It Is

EvoGym is a local self-improvement game environment. When an agent fails, EvoGym:

1. **Records** the failure trajectory
2. **Diagnoses** the missing capability
3. **Generates** practice worlds that isolate that capability
4. **Writes** a reusable SKILL.md file
5. **Tests** whether the skill transfers to held-out and adversarial levels
6. **Promotes** the skill only if performance improves — or **rejects** it if it overfits

The world doesn't evolve randomly. **It evolves into a curriculum from the agent's own failures.**

## Why It Matters

Recursive self-improvement needs more than reflection. When agents simply "reflect" on failures, they often overfit — learning a rule that helps the last failure but hurts on new scenarios. EvoGym solves this with **failure-conditioned curriculum generation** and a **transfer gate** that prevents brittle skills from being promoted.

## Hackathon Fit

| Theme | How EvoGym Fits |
|-------|----------------|
| **Recursive Intelligence** | The agent modifies its future behavior by generating and testing new skills from its own failures |
| **Continual Learning** | Failures become curricula and reusable skills that persist across runs |
| **Self-Improvement Stack** | Traces → diagnosis → practice worlds → skills → transfer gates → promotion |

## Gemini / Ollama / Mock

EvoGym supports three LLM modes with automatic fallback:

| Mode | Description |
|------|-------------|
| **Gemini** | Uses Google's Gemini API for diagnosis, curriculum gen, and skill writing |
| **Ollama** | Uses a local LLM (default: `qwen2.5:7b`) as fallback |
| **Mock** | Fully deterministic, no API keys needed — always works |

The fallback chain is: **Gemini → Ollama → Mock**

Set `EVOGYM_MODE=auto` (default) to use the best available backend.

## How to Run

```bash
# Install
pip install -e ".[dev]"

# Run the full demo pipeline
python -m evogym.cli demo

# Run tests
pytest -q

# Start web UI
python -m evogym.cli serve
```

### Individual Commands

```bash
python -m evogym.cli init-demo          # Create directories
python -m evogym.cli run-baseline       # Run baseline agent
python -m evogym.cli diagnose           # Diagnose failures
python -m evogym.cli generate-curricula # Generate practice worlds
python -m evogym.cli generate-skills    # Generate SKILL.md files
python -m evogym.cli evaluate           # Run full evaluation
python -m evogym.cli report             # Generate reports
python -m evogym.cli info               # Show config
```

### With LLM modes

```bash
python -m evogym.cli diagnose --mode gemini
python -m evogym.cli diagnose --mode ollama
python -m evogym.cli diagnose --mode mock
python -m evogym.cli demo --mode auto
```

## Demo Output

```
EvoGym Evaluation Results

Baseline:     Train 2/6  Heldout 1/5  Adversarial 1/5
Reflection:   Train 4/6  Heldout 2/5  Adversarial 0/5  → REJECTED (overfit)
EvoGym:       Train 5/6  Heldout 4/5  Adversarial 3/5  → PROMOTED (transfer verified)
```

## Configuration

Copy `.env.example` to `.env`:

```bash
GEMINI_API_KEY=your-key-here
GEMINI_MODEL=gemini-3.5-flash
OLLAMA_MODEL=qwen2.5:7b
EVOGYM_MODE=auto
```

## Research Question

> Can failure-conditioned world generation produce more transferable agent skills than reflection alone?

## Project Structure

```
evogym/
  evogym/          # Core Python package
    agent.py       # Baseline, Reflection, EvoGym agents
    grid.py        # Grid-world engine
    diagnosis.py   # Failure analysis
    curriculum.py  # Practice world generation
    skills.py      # SKILL.md generation
    evaluator.py   # Cross-split evaluation
    promotion.py   # Transfer-gated promotion
    gemini.py      # LLM integration (Gemini/Ollama/Mock)
    cli.py         # Typer CLI
    app.py         # FastAPI web server
  web/             # Frontend (HTML/CSS/JS)
  data/            # Seed, heldout, adversarial levels
  skills/          # Generated SKILL.md files
  curricula/       # Generated practice levels
  runs/            # Traces and evaluation results
  reports/         # HTML and Markdown reports
  tests/           # pytest test suite
```

---

*Built for the 2026 AI Engineer World's Fair Hackathon.*
