"""Promotion logic — decide whether to promote or reject a skill."""

from __future__ import annotations

from .models import PromotionResult


def naive_promote(train_delta: float, skill_name: str = "") -> PromotionResult:
    """Naive promotion: promote if training improved at all."""
    promoted = train_delta > 0
    return PromotionResult(
        skill_name=skill_name,
        promoted=promoted,
        reason="Train improved" if promoted else "No train improvement",
        method="naive",
    )


def evogym_promote(
    skill_name: str,
    train_delta: float,
    heldout_delta: float,
    adversarial_delta: float,
    practice_score: float,
    adversarial_regressions: int,
    min_practice_score: float = 0.70,
    min_heldout_delta: float = 0.01,
    max_adversarial_regressions: int = 0,
) -> PromotionResult:
    """EvoGym transfer-gated promotion.

    Requires:
    - No training regression
    - Held-out improvement ≥ threshold
    - No adversarial regression
    - Practice score ≥ threshold
    - Zero adversarial regressions
    """
    promoted = (
        train_delta >= 0
        and heldout_delta >= min_heldout_delta
        and adversarial_delta >= 0
        and practice_score >= min_practice_score
        and adversarial_regressions <= max_adversarial_regressions
    )

    reasons: list[str] = []
    if train_delta < 0:
        reasons.append(f"train regressed ({train_delta:+.2f})")
    if heldout_delta < min_heldout_delta:
        reasons.append(f"heldout delta too low ({heldout_delta:+.2f})")
    if adversarial_delta < 0:
        reasons.append(f"adversarial regressed ({adversarial_delta:+.2f})")
    if practice_score < min_practice_score:
        reasons.append(f"practice score too low ({practice_score:.2f})")
    if adversarial_regressions > max_adversarial_regressions:
        reasons.append(f"adversarial regressions ({adversarial_regressions})")

    if promoted:
        reason = "Transfer verified — improved heldout/adversarial"
    else:
        reason = "REJECTED — " + "; ".join(reasons)

    return PromotionResult(
        skill_name=skill_name,
        promoted=promoted,
        reason=reason,
        method="evogym",
    )
