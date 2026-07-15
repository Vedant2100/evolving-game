"""CLI — Typer commands for the full EvoGym pipeline."""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from .config import (
    RUNS_DIR, CURRICULA_GENERATED_DIR, SKILLS_GENERATED_DIR,
    REPORTS_DIR, DATA_DIR, resolve_mode,
)

app = typer.Typer(name="evogym", help="EvoGym: A game world that evolves to teach agents.")
console = Console()


@app.command()
def init_demo():
    """Create demo directories and seed data."""
    for d in [RUNS_DIR, CURRICULA_GENERATED_DIR, SKILLS_GENERATED_DIR, REPORTS_DIR]:
        d.mkdir(parents=True, exist_ok=True)
    console.print("[green]✓[/green] Demo directories initialized")


@app.command()
def run_baseline(
    mode: str = typer.Option("auto", help="LLM mode: mock, gemini, ollama, auto"),
    quick: bool = typer.Option(False, "--quick", "-q", help="Only run 1 level per split for speed"),
):
    """Run baseline agent on all levels and save traces."""
    from .agent import make_baseline_agent
    from .levels import load_seed_levels, load_heldout_levels, load_adversarial_levels
    from .runner import run_agent
    from .trace import save_traces

    resolved = resolve_mode(mode)
    all_traces = []

    for label, levels in [("train", load_seed_levels()), ("heldout", load_heldout_levels()), ("adversarial", load_adversarial_levels())]:
        levels_to_run = levels[:1] if quick else levels
        for level in levels_to_run:
            agent = make_baseline_agent(mode=resolved)  # fresh per level
            trace = run_agent(agent, level, agent_name="baseline")
            all_traces.append(trace)
            status = "[green]✓[/green]" if trace.success else "[red]✗[/red]"
            console.print(f"  {status} [{label}] {level.name}: {trace.failure_reason or 'SUCCESS'}")

    path = save_traces(all_traces, "baseline.json")
    console.print(f"\n[green]✓[/green] Saved {len(all_traces)} traces to {path}")


@app.command()
def diagnose(mode: str = typer.Option("auto", help="LLM mode: mock, gemini, ollama, auto")):
    """Diagnose baseline failures."""
    from .trace import load_traces
    from .diagnosis import diagnose_traces
    from .gemini import llm_diagnose

    resolved = resolve_mode(mode)
    console.print(f"[cyan]Mode: {resolved}[/cyan]")

    traces = load_traces("baseline.json")
    failed = [t for t in traces if not t.success]
    console.print(f"  Found {len(failed)} failed traces")

    if resolved in ("gemini", "ollama"):
        diagnoses = llm_diagnose(traces, resolved)
    else:
        diagnoses = diagnose_traces(traces)

    # Save
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    path = RUNS_DIR / "diagnoses.json"
    with open(path, "w") as f:
        json.dump([d.model_dump() for d in diagnoses], f, indent=2)

    for d in diagnoses:
        console.print(f"  [yellow]⚠[/yellow] {d.failure_mode}: {d.missing_capability} [dim]({d.source})[/dim]")
    console.print(f"\n[green]✓[/green] Saved {len(diagnoses)} diagnoses to {path}")


@app.command()
def generate_curricula(mode: str = typer.Option("auto", help="LLM mode: mock, gemini, ollama, auto")):
    """Generate practice levels from diagnoses."""
    from .models import Diagnosis, Curriculum
    from .curriculum import generate_all_curricula, save_curricula
    from .gemini import llm_generate_curriculum

    resolved = resolve_mode(mode)
    console.print(f"[cyan]Mode: {resolved}[/cyan]")

    path = RUNS_DIR / "diagnoses.json"
    if not path.exists():
        console.print("[red]No diagnoses found. Run 'diagnose' first.[/red]")
        raise typer.Exit(1)

    with open(path) as f:
        diagnoses = [Diagnosis(**d) for d in json.load(f)]

    # Try LLM first, fall back to mock
    if resolved in ("gemini", "ollama"):
        llm_result = llm_generate_curriculum(diagnoses, resolved)
        if llm_result:
            console.print(f"  [green]Got {len(llm_result)} curricula from {resolved}[/green]")
            curricula = [Curriculum(**c) for c in llm_result]
        else:
            curricula = generate_all_curricula(diagnoses)
    else:
        curricula = generate_all_curricula(diagnoses)

    paths = save_curricula(curricula)

    for c in curricula:
        console.print(f"  [green]✓[/green] {c.id}: {len(c.worlds)} practice worlds")
    console.print(f"\n[green]✓[/green] Saved {len(paths)} curricula to {CURRICULA_GENERATED_DIR}")


@app.command()
def generate_skills(mode: str = typer.Option("auto", help="LLM mode: mock, gemini, ollama, auto")):
    """Compile agent code modules from diagnoses using qwen2.5-coder."""
    from .models import Diagnosis
    from .skills import generate_and_save_skills

    resolved = resolve_mode(mode)
    console.print(f"[cyan]Mode: {resolved}[/cyan]")

    path = RUNS_DIR / "diagnoses.json"
    if not path.exists():
        console.print("[red]No diagnoses found. Run 'diagnose' first.[/red]")
        raise typer.Exit(1)

    with open(path) as f:
        diagnoses = [Diagnosis(**d) for d in json.load(f)]

    # Compile dynamic skills into python executables
    paths = generate_and_save_skills(diagnoses, resolved)
    console.print(f"\n[green]✓[/green] Saved compiled skills to {SKILLS_GENERATED_DIR}")


@app.command()
def evaluate(
    mode: str = typer.Option("auto", help="LLM mode: mock, gemini, ollama, auto"),
    quick: bool = typer.Option(False, "--quick", "-q", help="Only run 1 level per split for speed"),
):
    """Evaluate all agents across all level splits."""
    from .evaluator import evaluate_all, save_evaluation

    resolved = resolve_mode(mode)
    console.print(f"[cyan]Mode: {resolved}[/cyan]")
    console.print("[cyan]Running evaluation...[/cyan]")
    result = evaluate_all(mode=resolved, quick=quick)
    path = save_evaluation(result)

    # Display results table
    table = Table(title="EvoGym Evaluation Results", show_header=True, header_style="bold cyan")
    table.add_column("Agent", style="bold")
    table.add_column("Train")
    table.add_column("Practice")
    table.add_column("Heldout")
    table.add_column("Adversarial")

    for a in result.agents:
        table.add_row(
            a.agent,
            f"{a.train.success}/{a.train.total}",
            f"{a.practice.success}/{a.practice.total}",
            f"{a.heldout.success}/{a.heldout.total}",
            f"{a.adversarial.success}/{a.adversarial.total}",
        )
    console.print(table)

    # Skill decisions
    if result.skills:
        skill_table = Table(title="Skill Promotion Decisions", show_header=True, header_style="bold cyan")
        skill_table.add_column("Skill")
        skill_table.add_column("Naive")
        skill_table.add_column("EvoGym")
        for s in result.skills:
            naive_style = "green" if s.naive_decision == "PROMOTED" else "red"
            evogym_style = "green" if s.evogym_decision == "PROMOTED" else "red"
            skill_table.add_row(
                s.skill_name,
                f"[{naive_style}]{s.naive_decision}[/{naive_style}]",
                f"[{evogym_style}]{s.evogym_decision}[/{evogym_style}]",
            )
        console.print(skill_table)

    console.print(f"\n[green]✓[/green] Saved evaluation to {path}")


@app.command()
def report():
    """Generate HTML and Markdown reports."""
    from .report import save_reports

    md_path, html_path = save_reports()
    console.print(f"[green]✓[/green] Report: {md_path}")
    console.print(f"[green]✓[/green] Report: {html_path}")


@app.command()
def serve(port: int = typer.Option(8000, help="Port to serve on")):
    """Start the FastAPI web server."""
    import uvicorn
    from .app import create_app

    app_instance = create_app()
    console.print(f"[cyan]Starting EvoGym server on http://localhost:{port}[/cyan]")
    uvicorn.run(app_instance, host="0.0.0.0", port=port)


@app.command()
def demo(
    mode: str = typer.Option("auto", help="LLM mode: mock, gemini, ollama, auto"),
    quick: bool = typer.Option(False, "--quick", "-q", help="Only run 1 level per split for speed"),
):
    """Run the full EvoGym pipeline end-to-end."""
    resolved = resolve_mode(mode)

    console.print(Panel.fit(
        "[bold cyan]EvoGym[/bold cyan]: A game world that evolves to teach agents",
        border_style="cyan",
    ))
    console.print(f"[dim]Mode: {resolved}[/dim]\n")

    # 1. Init
    console.print("[bold]Step 1: Initialize[/bold]")
    init_demo()
    console.print()

    # 2. Run baseline
    console.print("[bold]Step 2: Run baseline agent[/bold]")
    run_baseline(mode=resolved, quick=quick)
    console.print()

    # 3. Diagnose
    console.print("[bold]Step 3: Diagnose failures[/bold]")
    diagnose(mode=resolved)
    console.print()

    # 4. Generate curricula
    console.print("[bold]Step 4: Generate practice worlds[/bold]")
    generate_curricula(mode=resolved)
    console.print()

    # 5. Generate skills
    console.print("[bold]Step 5: Generate skills[/bold]")
    generate_skills(mode=resolved)
    console.print()

    # 6. Evaluate
    console.print("[bold]Step 6: Evaluate all agents[/bold]")
    evaluate(mode=resolved, quick=quick)
    console.print()

    # 7. Report
    console.print("[bold]Step 7: Generate report[/bold]")
    report()
    console.print()

    # 8. Summary
    console.print(Panel.fit(
        "[bold green]Demo complete![/bold green]\n\n"
        f"  Reports: reports/report.html, reports/report.md\n"
        f"  Evaluation: runs/evaluation.json\n"
        f"  Practice worlds: curricula/generated/\n"
        f"  Skills: skills/generated/\n"
        f"  Mode: {resolved}\n\n"
        "  Start web UI: python -m evogym.cli serve",
        border_style="green",
    ))


@app.command()
def info():
    """Show current configuration and mode."""
    from .config import GEMINI_API_KEY, GEMINI_MODEL, OLLAMA_MODEL, OLLAMA_BASE_URL, EVOGYM_MODE, _ollama_available

    resolved = resolve_mode("auto")
    console.print(f"[bold]EvoGym Configuration[/bold]")
    console.print(f"  EVOGYM_MODE:    {EVOGYM_MODE}")
    console.print(f"  Resolved mode:  [cyan]{resolved}[/cyan]")
    console.print(f"  GEMINI_API_KEY: {'[green]set[/green]' if GEMINI_API_KEY else '[red]not set[/red]'}")
    console.print(f"  GEMINI_MODEL:   {GEMINI_MODEL}")
    console.print(f"  OLLAMA_MODEL:   {OLLAMA_MODEL}")
    console.print(f"  OLLAMA_BASE_URL:{OLLAMA_BASE_URL}")
    console.print(f"  Ollama status:  {'[green]available[/green]' if _ollama_available() else '[yellow]not available[/yellow]'}")


if __name__ == "__main__":
    app()
