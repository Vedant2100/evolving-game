"""LLM integration — Gemini, Ollama, and mock fallback.

Priority: Gemini → Ollama → Mock
"""

from __future__ import annotations

import json
import urllib.request
import urllib.error
from pathlib import Path

from rich.console import Console

from .config import (
    GEMINI_API_KEY, GEMINI_MODEL,
    OLLAMA_MODEL, OLLAMA_BASE_URL,
    RUNS_DIR, resolve_mode,
)
from .models import Trace, Diagnosis, Curriculum

console = Console()

# ── Gemini API ───────────────────────────────────────────────────────────

def _gemini_request(prompt: str) -> str:
    """Call Gemini REST API (google-genai)."""
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY not set")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2},
    }
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read().decode())

    try:
        return result["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError) as e:
        raise RuntimeError(f"Unexpected Gemini response: {result}") from e


# ── Ollama API ───────────────────────────────────────────────────────────

def _ollama_request(prompt: str) -> str:
    """Call local Ollama REST API."""
    url = f"{OLLAMA_BASE_URL}/api/generate"
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.2},
    }
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as resp:
        result = json.loads(resp.read().decode())
    return result.get("response", "")


# ── Dispatcher ───────────────────────────────────────────────────────────

def _llm_request(prompt: str, mode: str) -> str:
    """Route to the appropriate LLM backend."""
    if mode == "gemini":
        return _gemini_request(prompt)
    elif mode == "ollama":
        return _ollama_request(prompt)
    else:
        raise ValueError(f"Cannot use LLM in mode={mode}")


def _save_llm_output(content: str, filename: str) -> Path:
    """Save raw LLM output for inspection."""
    outdir = RUNS_DIR / "llm_outputs"
    outdir.mkdir(parents=True, exist_ok=True)
    path = outdir / filename
    with open(path, "w") as f:
        f.write(content)
    return path


def _extract_json(text: str) -> str:
    """Extract JSON from LLM response (strip markdown fences)."""
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first and last fence lines
        start = 1
        end = len(lines)
        for i in range(len(lines) - 1, 0, -1):
            if lines[i].strip().startswith("```"):
                end = i
                break
        text = "\n".join(lines[start:end])
    return text.strip()


# ═════════════════════════════════════════════════════════════════════════
# Public API
# ═════════════════════════════════════════════════════════════════════════

def llm_diagnose(traces: list[Trace], mode: str | None = None) -> list[Diagnosis]:
    """Use LLM to diagnose failed traces."""
    mode = resolve_mode(mode)
    if mode == "mock":
        from .diagnosis import diagnose_traces
        return diagnose_traces(traces)

    failed = [t for t in traces if not t.success]
    if not failed:
        return []

    prompt = """You are an AI game analyst. Analyze these failed game traces and diagnose what capabilities the agent is missing.

For each unique failure mode, output a JSON object with:
- failure_id: the level_id
- failure_mode: one of [missing_key_door_reasoning, trap_blindness, missing_switch_planning, decoy_overfitting, poor_backtracking]
- missing_capability: description of what the agent needs to learn
- evidence: list of evidence strings
- recommended_practice_worlds: list of practice world IDs

Return a JSON array of diagnosis objects.

Failed traces:
"""
    for t in failed[:5]:  # Limit to avoid token overflow
        prompt += json.dumps(t.model_dump(), indent=2)[:2000] + "\n---\n"

    try:
        console.print(f"  [cyan]Calling {mode} for diagnosis...[/cyan]")
        raw = _llm_request(prompt, mode)
        _save_llm_output(raw, f"diagnose_{mode}.txt")
        cleaned = _extract_json(raw)
        data = json.loads(cleaned)
        if isinstance(data, dict):
            data = [data]
        diagnoses = []
        for d in data:
            d["source"] = mode
            diagnoses.append(Diagnosis(**d))
        return diagnoses
    except Exception as e:
        console.print(f"  [yellow]LLM diagnosis failed ({e}), falling back to mock[/yellow]")
        from .diagnosis import diagnose_traces
        return diagnose_traces(traces)


def llm_generate_curriculum(diagnoses: list[Diagnosis], mode: str | None = None) -> list[dict]:
    """Use LLM to generate practice level curricula."""
    mode = resolve_mode(mode)
    if mode == "mock":
        return []  # Will use deterministic generator

    prompt = """You are an AI curriculum designer for a grid-world game. Given these failure diagnoses, generate practice levels.

For each diagnosis, generate 3 practice levels (easy, medium, hard) as a JSON curriculum.

Each curriculum should have:
- id: curriculum ID
- source_failure_mode: the failure mode
- target_skill: skill filename (e.g., "key_door_skill.md")
- worlds: array of practice worlds, each with:
  - id, difficulty, description, teaches (list of sub-skills)

Diagnoses:
"""
    for d in diagnoses:
        prompt += json.dumps(d.model_dump(), indent=2) + "\n---\n"

    prompt += "\nReturn a JSON array of curriculum objects."

    try:
        console.print(f"  [cyan]Calling {mode} for curriculum generation...[/cyan]")
        raw = _llm_request(prompt, mode)
        _save_llm_output(raw, f"curriculum_{mode}.txt")
        cleaned = _extract_json(raw)
        return json.loads(cleaned)
    except Exception as e:
        console.print(f"  [yellow]LLM curriculum gen failed ({e}), using mock[/yellow]")
        return []


def llm_generate_skill(curriculum_json: dict, mode: str | None = None) -> str:
    """Use LLM to generate a SKILL.md file."""
    mode = resolve_mode(mode)
    if mode == "mock":
        return ""

    prompt = f"""You are an AI skill writer for a grid-world game agent. Given this curriculum, write a SKILL.md file.

The skill should be a clear, step-by-step instruction set that an agent can follow.

Curriculum:
{json.dumps(curriculum_json, indent=2)}

Write the skill as markdown with:
1. A title (# Skill: ...)
2. Step-by-step instructions
3. When to apply section
4. Transfer criteria section

Return only the markdown content.
"""

    try:
        console.print(f"  [cyan]Calling {mode} for skill generation...[/cyan]")
        raw = _llm_request(prompt, mode)
        skill_name = curriculum_json.get("target_skill", "unknown_skill.md")
        _save_llm_output(raw, f"skill_{skill_name}_{mode}.txt")
        return raw
    except Exception as e:
        console.print(f"  [yellow]LLM skill gen failed ({e}), using mock[/yellow]")
        return ""


def llm_predict_action(prompt: str, mode: str | None = None) -> str:
    """Query the LLM to predict the next action."""
    mode = resolve_mode(mode)
    if mode == "mock":
        # In mock mode, we fallback to a wait
        return "wait"
    
    try:
        raw = _llm_request(prompt, mode).strip().lower()
        # Clean up output in case LLM wraps it in markdown, code blocks, or punctuation
        raw = raw.replace("`", "").replace(".", "").strip()
        
        # Look for the first valid action keyword in the response
        for action in ["up", "down", "left", "right", "wait"]:
            if action in raw:
                return action
        return "wait"
    except Exception as e:
        console.print(f"  [yellow]LLM action prediction failed ({e}), defaulting to wait[/yellow]")
        return "wait"

