"""Pydantic models for EvoGym data structures."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


# ── Level primitives ─────────────────────────────────────────────────────

class KeyObj(BaseModel):
    color: str
    pos: list[int]  # [x, y]


class DoorObj(BaseModel):
    color: str
    pos: list[int]
    locked: bool = True


class TrapObj(BaseModel):
    pos: list[int]


class SwitchObj(BaseModel):
    pos: list[int]
    target: list[int]  # position it affects (e.g. opens a bridge/door)
    effect: str = "open"  # open | close | toggle


class Level(BaseModel):
    id: str
    name: str
    split: str = "train"  # train | heldout | adversarial | practice
    width: int = 8
    height: int = 8
    start: list[int]  # [x, y]
    goal: list[int]
    walls: list[list[int]] = Field(default_factory=list)
    keys: list[KeyObj] = Field(default_factory=list)
    doors: list[DoorObj] = Field(default_factory=list)
    traps: list[TrapObj] = Field(default_factory=list)
    switches: list[SwitchObj] = Field(default_factory=list)
    max_steps: int = 40
    target_skill: str = ""


# ── Trace / trajectory ──────────────────────────────────────────────────

class TraceStep(BaseModel):
    pos: list[int]
    action: str
    inventory: list[str] = Field(default_factory=list)


class TraceEvent(BaseModel):
    type: str  # saw_key, hit_locked_door, picked_key, stepped_trap, hit_switch, reached_goal
    color: str = ""
    pos: list[int] = Field(default_factory=list)
    detail: str = ""


class Trace(BaseModel):
    run_id: str = ""
    level_id: str
    agent: str
    success: bool
    failure_reason: str = ""
    steps: list[TraceStep] = Field(default_factory=list)
    events: list[TraceEvent] = Field(default_factory=list)
    step_count: int = 0


# ── Diagnosis ────────────────────────────────────────────────────────────

class Diagnosis(BaseModel):
    failure_id: str
    level_id: str = ""
    failure_mode: str
    missing_capability: str
    evidence: list[str] = Field(default_factory=list)
    recommended_practice_worlds: list[str] = Field(default_factory=list)
    source: str = "mock"  # mock | gemini | ollama


# ── Curriculum ───────────────────────────────────────────────────────────

class CurriculumWorld(BaseModel):
    id: str
    difficulty: str = ""  # easy | medium | hard
    description: str = ""
    teaches: list[str] = Field(default_factory=list)
    level: Level | None = None


class Curriculum(BaseModel):
    id: str
    source_failure_mode: str
    target_skill: str
    worlds: list[CurriculumWorld] = Field(default_factory=list)
    source: str = "mock"


# ── Evaluation ───────────────────────────────────────────────────────────

class SplitResult(BaseModel):
    success: int = 0
    total: int = 0
    rate: float = 0.0
    avg_steps: float = 0.0


class AgentEval(BaseModel):
    agent: str
    train: SplitResult = Field(default_factory=SplitResult)
    practice: SplitResult = Field(default_factory=SplitResult)
    heldout: SplitResult = Field(default_factory=SplitResult)
    adversarial: SplitResult = Field(default_factory=SplitResult)


class SkillEvaluation(BaseModel):
    skill_name: str
    practice_score: float = 0.0
    train_delta: float = 0.0
    heldout_delta: float = 0.0
    adversarial_delta: float = 0.0
    adversarial_regressions: int = 0
    naive_decision: str = ""
    evogym_decision: str = ""


class EvalResult(BaseModel):
    agents: list[AgentEval] = Field(default_factory=list)
    skills: list[SkillEvaluation] = Field(default_factory=list)
    traces: list[Trace] = Field(default_factory=list)


# ── Promotion ────────────────────────────────────────────────────────────

class PromotionResult(BaseModel):
    skill_name: str
    promoted: bool
    reason: str = ""
    method: str = "evogym"  # naive | evogym
