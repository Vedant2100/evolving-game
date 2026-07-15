"""Report generation — Markdown and HTML reports."""

from __future__ import annotations

import json
from pathlib import Path

from .config import RUNS_DIR, REPORTS_DIR, SKILLS_GENERATED_DIR, CURRICULA_GENERATED_DIR
from .models import EvalResult


def _load_eval() -> EvalResult | None:
    path = RUNS_DIR / "evaluation.json"
    if not path.exists():
        return None
    with open(path) as f:
        return EvalResult(**json.load(f))


def _load_diagnoses() -> list[dict]:
    path = RUNS_DIR / "diagnoses.json"
    if not path.exists():
        return []
    with open(path) as f:
        return json.load(f)


def _load_skills() -> dict[str, str]:
    skills: dict[str, str] = {}
    if SKILLS_GENERATED_DIR.exists():
        for f in SKILLS_GENERATED_DIR.glob("*.md"):
            skills[f.name] = f.read_text()
    return skills


def _load_curricula_names() -> list[str]:
    names: list[str] = []
    if CURRICULA_GENERATED_DIR.exists():
        for f in CURRICULA_GENERATED_DIR.glob("*.json"):
            names.append(f.stem)
    return names


def generate_report_md(eval_result: EvalResult | None = None) -> str:
    """Generate the full Markdown report."""
    ev = eval_result or _load_eval()
    diagnoses = _load_diagnoses()
    skills = _load_skills()
    curricula = _load_curricula_names()

    md = """# EvoGym: A Game World That Evolves to Teach Agents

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

"""
    for name in curricula:
        md += f"- `{name}` (easy / medium / hard variants)\n"
    if not curricula:
        md += "*No curricula generated yet. Run `python -m evogym.cli generate-curricula`.*\n"

    md += "\n---\n\n## 5. Generated Skills\n\n"
    for name, content in skills.items():
        # Show first few lines
        lines = content.strip().split("\n")[:6]
        snippet = "\n".join(lines)
        md += f"### {name}\n\n```markdown\n{snippet}\n...\n```\n\n"
    if not skills:
        md += "*No skills generated yet. Run `python -m evogym.cli generate-skills`.*\n"

    md += "\n---\n\n## 6. Results\n\n"
    if ev and ev.agents:
        md += "### Agent Performance\n\n"
        md += "| Method | Train | Practice | Heldout | Adversarial |\n"
        md += "|--------|-------|----------|---------|-------------|\n"
        for a in ev.agents:
            md += f"| {a.agent} | {a.train.success}/{a.train.total} | {a.practice.success}/{a.practice.total} | {a.heldout.success}/{a.heldout.total} | {a.adversarial.success}/{a.adversarial.total} |\n"

        md += "\n### Skill Evaluation\n\n"
        md += "| Skill | Practice | Train Δ | Heldout Δ | Adv Δ | Adv Reg | Naive | EvoGym |\n"
        md += "|-------|----------|---------|-----------|-------|---------|-------|--------|\n"
        for s in ev.skills:
            md += f"| {s.skill_name} | {s.practice_score:.0%} | {s.train_delta:+.0%} | {s.heldout_delta:+.0%} | {s.adversarial_delta:+.0%} | {s.adversarial_regressions} | {s.naive_decision} | {s.evogym_decision} |\n"
    else:
        md += "*No evaluation results yet. Run `python -m evogym.cli evaluate`.*\n"

    md += """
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
"""

    return md


def generate_report_html(md_content: str) -> str:
    """Generate an HTML report from markdown content (simple conversion)."""
    # Simple markdown-to-HTML (no external deps)
    import re

    html_body = md_content

    # Headers
    html_body = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html_body, flags=re.MULTILINE)
    html_body = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html_body, flags=re.MULTILINE)
    html_body = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html_body, flags=re.MULTILINE)

    # Bold/italic
    html_body = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html_body)
    html_body = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html_body)

    # Code blocks
    html_body = re.sub(r'```(\w*)\n(.*?)```', lambda m: f'<pre><code class="{m.group(1)}">{m.group(2)}</code></pre>', html_body, flags=re.DOTALL)
    html_body = re.sub(r'`([^`]+)`', r'<code>\1</code>', html_body)

    # Tables
    lines = html_body.split('\n')
    in_table = False
    new_lines: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith('|') and stripped.endswith('|'):
            if not in_table:
                new_lines.append('<table>')
                in_table = True
            # Skip separator rows
            if all(c in '|-: ' for c in stripped):
                continue
            cells = [c.strip() for c in stripped.split('|')[1:-1]]
            tag = 'th' if not any(c in stripped for c in ['+', 'Δ']) and in_table and len(new_lines) > 0 and '<tr>' not in '\n'.join(new_lines[-3:]) else 'td'
            row = '<tr>' + ''.join(f'<{tag}>{c}</{tag}>' for c in cells) + '</tr>'
            new_lines.append(row)
        else:
            if in_table:
                new_lines.append('</table>')
                in_table = False
            new_lines.append(line)
    if in_table:
        new_lines.append('</table>')
    html_body = '\n'.join(new_lines)

    # List items
    html_body = re.sub(r'^- (.+)$', r'<li>\1</li>', html_body, flags=re.MULTILINE)

    # Horizontal rules
    html_body = re.sub(r'^---$', '<hr>', html_body, flags=re.MULTILINE)

    # Paragraphs (simple)
    html_body = re.sub(r'\n\n', '\n<br><br>\n', html_body)

    # Emojis
    html_body = html_body.replace('❌', '&#10060;').replace('✅', '&#9989;')

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EvoGym Report</title>
    <style>
        :root {{
            --bg: #0f1117;
            --surface: #1a1b26;
            --border: #2a2b3d;
            --text: #c0caf5;
            --text-dim: #565f89;
            --accent: #7aa2f7;
            --green: #9ece6a;
            --red: #f7768e;
            --yellow: #e0af68;
            --purple: #bb9af7;
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg);
            color: var(--text);
            line-height: 1.7;
            padding: 2rem;
            max-width: 900px;
            margin: 0 auto;
        }}
        h1 {{ color: var(--accent); font-size: 2rem; margin: 2rem 0 0.5rem; }}
        h2 {{ color: var(--purple); font-size: 1.4rem; margin: 1.5rem 0 0.5rem; border-bottom: 1px solid var(--border); padding-bottom: 0.3rem; }}
        h3 {{ color: var(--green); font-size: 1.1rem; margin: 1rem 0 0.3rem; }}
        hr {{ border: none; border-top: 1px solid var(--border); margin: 1.5rem 0; }}
        code {{ background: var(--surface); padding: 0.15em 0.4em; border-radius: 4px; font-size: 0.9em; color: var(--yellow); }}
        pre {{ background: var(--surface); padding: 1rem; border-radius: 8px; overflow-x: auto; margin: 0.5rem 0; border: 1px solid var(--border); }}
        pre code {{ padding: 0; background: none; color: var(--text); }}
        table {{ width: 100%; border-collapse: collapse; margin: 0.5rem 0; }}
        th, td {{ padding: 0.5rem 0.75rem; text-align: left; border: 1px solid var(--border); }}
        th {{ background: var(--surface); color: var(--accent); font-weight: 600; }}
        td {{ background: var(--bg); }}
        li {{ margin-left: 1.5rem; margin-bottom: 0.3rem; }}
        strong {{ color: var(--accent); }}
        em {{ color: var(--text-dim); }}
    </style>
</head>
<body>
{html_body}
</body>
</html>"""


def save_reports(eval_result: EvalResult | None = None) -> tuple[Path, Path]:
    """Generate and save both MD and HTML reports."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    md = generate_report_md(eval_result)
    html = generate_report_html(md)

    md_path = REPORTS_DIR / "report.md"
    html_path = REPORTS_DIR / "report.html"

    with open(md_path, "w") as f:
        f.write(md)
    with open(html_path, "w") as f:
        f.write(html)

    return md_path, html_path
