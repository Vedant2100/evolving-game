"""Evaluator — run all agents across all level splits and compute metrics."""

from __future__ import annotations

import json
from pathlib import Path

from .agent import AGENT_REGISTRY
from .config import RUNS_DIR
from .levels import load_all_levels
from .models import AgentEval, EvalResult, SkillEvaluation, SplitResult, Trace
from .promotion import naive_promote, evogym_promote
from .runner import run_agent


def _compute_split(traces: list[Trace]) -> SplitResult:
    if not traces:
        return SplitResult()
    successes = sum(1 for t in traces if t.success)
    avg_steps = sum(t.step_count for t in traces) / len(traces) if traces else 0
    return SplitResult(
        success=successes,
        total=len(traces),
        rate=successes / len(traces) if traces else 0,
        avg_steps=round(avg_steps, 1),
    )


def evaluate_agent(agent_name: str, splits: dict[str, list], mode: str = "auto", quick: bool = False) -> tuple[AgentEval, list[Trace]]:
    """Evaluate a single agent across all level splits."""
    factory = AGENT_REGISTRY[agent_name]
    all_traces: list[Trace] = []
    split_traces: dict[str, list[Trace]] = {}

    for split_name, levels in splits.items():
        traces: list[Trace] = []
        levels_to_run = levels[:1] if quick else levels
        for level in levels_to_run:
            agent_fn = factory(mode=mode)  # Fresh agent per level
            trace = run_agent(agent_fn, level, agent_name=agent_name)
            traces.append(trace)
        split_traces[split_name] = traces
        all_traces.extend(traces)

    return AgentEval(
        agent=agent_name,
        train=_compute_split(split_traces.get("train", [])),
        practice=_compute_split(split_traces.get("practice", [])),
        heldout=_compute_split(split_traces.get("heldout", [])),
        adversarial=_compute_split(split_traces.get("adversarial", [])),
    ), all_traces


def evaluate_all(mode: str = "auto", quick: bool = False) -> EvalResult:
    """Run full evaluation: baseline, reflection, evogym across all splits."""
    splits = load_all_levels()
    all_traces: list[Trace] = []
    agents: list[AgentEval] = []

    for agent_name in ["baseline", "reflection", "evogym"]:
        ae, traces = evaluate_agent(agent_name, splits, mode=mode, quick=quick)
        agents.append(ae)
        all_traces.extend(traces)

    # Compute skill evaluations
    baseline = agents[0]
    skills: list[SkillEvaluation] = []

    # Reflection skill = "nearest_object_overfit"
    reflection = agents[1]
    ref_skill = SkillEvaluation(
        skill_name="nearest_object_overfit",
        practice_score=reflection.practice.rate,
        train_delta=reflection.train.rate - baseline.train.rate,
        heldout_delta=reflection.heldout.rate - baseline.heldout.rate,
        adversarial_delta=reflection.adversarial.rate - baseline.adversarial.rate,
        adversarial_regressions=max(0, baseline.adversarial.success - reflection.adversarial.success),
    )
    naive_result = naive_promote(ref_skill.train_delta, "nearest_object_overfit")
    evogym_result = evogym_promote(
        "nearest_object_overfit",
        ref_skill.train_delta,
        ref_skill.heldout_delta,
        ref_skill.adversarial_delta,
        ref_skill.practice_score,
        ref_skill.adversarial_regressions,
    )
    ref_skill.naive_decision = "PROMOTED" if naive_result.promoted else "REJECTED"
    ref_skill.evogym_decision = "REJECTED" if not evogym_result.promoted else "PROMOTED"
    skills.append(ref_skill)

    # EvoGym skills
    evogym_eval = agents[2]
    for skill_name in ["key_door_skill", "trap_avoidance_skill", "switch_planning_skill", "backtracking_skill"]:
        sk = SkillEvaluation(
            skill_name=skill_name,
            practice_score=evogym_eval.practice.rate,
            train_delta=evogym_eval.train.rate - baseline.train.rate,
            heldout_delta=evogym_eval.heldout.rate - baseline.heldout.rate,
            adversarial_delta=evogym_eval.adversarial.rate - baseline.adversarial.rate,
            adversarial_regressions=max(0, baseline.adversarial.success - evogym_eval.adversarial.success),
        )
        naive_r = naive_promote(sk.train_delta, skill_name)
        evogym_r = evogym_promote(
            skill_name, sk.train_delta, sk.heldout_delta,
            sk.adversarial_delta, sk.practice_score, sk.adversarial_regressions,
        )
        sk.naive_decision = "PROMOTED" if naive_r.promoted else "REJECTED"
        sk.evogym_decision = "PROMOTED" if evogym_r.promoted else "REJECTED"
        skills.append(sk)

    return EvalResult(agents=agents, skills=skills, traces=all_traces)


def save_evaluation(result: EvalResult, directory: Path | None = None) -> Path:
    """Save evaluation results to JSON."""
    d = directory or RUNS_DIR
    d.mkdir(parents=True, exist_ok=True)
    path = d / "evaluation.json"
    with open(path, "w") as f:
        json.dump(result.model_dump(), f, indent=2)
    return path
