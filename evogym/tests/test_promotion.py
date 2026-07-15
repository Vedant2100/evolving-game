"""Tests for promotion logic."""

import pytest
from evogym.promotion import naive_promote, evogym_promote


class TestNaivePromote:
    def test_promotes_train_improvement(self):
        result = naive_promote(0.10, "test_skill")
        assert result.promoted

    def test_rejects_no_improvement(self):
        result = naive_promote(0.0, "test_skill")
        assert not result.promoted

    def test_rejects_regression(self):
        result = naive_promote(-0.05, "test_skill")
        assert not result.promoted


class TestEvoGymPromote:
    def test_promotes_transferred_skill(self):
        result = evogym_promote(
            skill_name="key_door_skill",
            train_delta=0.20,
            heldout_delta=0.15,
            adversarial_delta=0.10,
            practice_score=0.85,
            adversarial_regressions=0,
        )
        assert result.promoted

    def test_rejects_adversarial_regression(self):
        result = evogym_promote(
            skill_name="overfit_skill",
            train_delta=0.30,  # Looks great on train!
            heldout_delta=0.10,
            adversarial_delta=-0.20,  # But regresses adversarial
            practice_score=0.80,
            adversarial_regressions=2,
        )
        assert not result.promoted

    def test_rejects_low_practice_score(self):
        result = evogym_promote(
            skill_name="weak_skill",
            train_delta=0.10,
            heldout_delta=0.05,
            adversarial_delta=0.05,
            practice_score=0.50,  # Below threshold
            adversarial_regressions=0,
        )
        assert not result.promoted

    def test_rejects_no_heldout_improvement(self):
        result = evogym_promote(
            skill_name="non_transfer",
            train_delta=0.20,
            heldout_delta=-0.05,  # Negative heldout delta
            adversarial_delta=0.0,
            practice_score=0.80,
            adversarial_regressions=0,
        )
        assert not result.promoted
