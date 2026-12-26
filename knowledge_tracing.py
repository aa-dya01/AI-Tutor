"""Bayesian Knowledge Tracing (BKT) implementation for AI Tutor."""

from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, roc_auc_score

import config


@dataclass
class BKTParams:
    """Standard 4-parameter Bayesian Knowledge Tracing specification."""

    p_init: float = config.BKT_DEFAULTS["p_init"]
    p_transit: float = config.BKT_DEFAULTS["p_transit"]
    p_guess: float = config.BKT_DEFAULTS["p_guess"]
    p_slip: float = config.BKT_DEFAULTS["p_slip"]

    def validate(self) -> None:
        for name, val in (
            ("p_init", self.p_init),
            ("p_transit", self.p_transit),
            ("p_guess", self.p_guess),
            ("p_slip", self.p_slip),
        ):
            if not (0.0 <= val <= 1.0):
                raise ValueError(f"{name} must be between 0 and 1, got {val}")


class BayesianKnowledgeTracer:
    """Tracks latent topic mastery probability P(L_t) across sequential attempts."""

    def __init__(self, params: BKTParams | None = None):
        self.params = params or BKTParams()
        self.params.validate()

    @staticmethod
    def predict_correct_probability(
        mastery_prob: float, p_guess: float, p_slip: float
    ) -> float:
        """Compute P(correct_t) = P(L_t)*(1 - P(S)) + (1 - P(L_t))*P(G)."""
        p_l = float(np.clip(mastery_prob, 0.0, 1.0))
        return p_l * (1.0 - p_slip) + (1.0 - p_l) * p_guess

    def update(
        self,
        prior_mastery: float,
        is_correct: bool,
        p_transit: float | None = None,
        p_guess: float | None = None,
        p_slip: float | None = None,
    ) -> float:
        """Apply exact Bayesian posterior update followed by learning transition.

        Returns updated mastery probability P(L_{t+1}) in [0.001, 0.999].
        """
        p_l = float(np.clip(prior_mastery, 0.001, 0.999))
        pt = self.params.p_transit if p_transit is None else p_transit
        pg = self.params.p_guess if p_guess is None else p_guess
        ps = self.params.p_slip if p_slip is None else p_slip

        if is_correct:
            numerator = p_l * (1.0 - ps)
            denominator = numerator + (1.0 - p_l) * pg
        else:
            numerator = p_l * ps
            denominator = numerator + (1.0 - p_l) * (1.0 - pg)

        posterior = p_l if denominator <= 1e-12 else (numerator / denominator)
        updated = posterior + (1.0 - posterior) * pt
        return float(np.clip(updated, 0.001, 0.999))

    def trace_sequence(
        self,
        observations: Iterable[bool],
        initial_mastery: float | None = None,
    ) -> List[Tuple[float, float, float]]:
        """Trace a sequence of observations.

        Returns list of (mastery_before, predicted_p_correct, mastery_after).
        """
        p_l = self.params.p_init if initial_mastery is None else float(initial_mastery)
        history: List[Tuple[float, float, float]] = []
        for obs in observations:
            p_corr = self.predict_correct_probability(
                p_l, self.params.p_guess, self.params.p_slip
            )
            p_next = self.update(p_l, bool(obs))
            history.append((round(p_l, 4), round(p_corr, 4), round(p_next, 4)))
            p_l = p_next
        return history

    @staticmethod
    def is_mastered(mastery_prob: float, threshold: float = config.MASTERY_THRESHOLD) -> bool:
        """Return True if mastery probability meets or exceeds mastery threshold."""
        return float(mastery_prob) >= threshold


def evaluate_bkt_on_interactions(interactions_csv_path) -> Dict[str, float]:
    """Evaluate BKT next-step response prediction on sequential interaction logs."""
    df = pd.read_csv(interactions_csv_path)
    df = df.sort_values(["student_id", "skill_name", "attempt_order"])

    tracer = BayesianKnowledgeTracer()
    y_true: List[int] = []
    y_prob: List[float] = []

    for (_student, _skill), group in df.groupby(["student_id", "skill_name"], sort=False):
        seq = group["correct"].astype(int).tolist()
        traced = tracer.trace_sequence([bool(x) for x in seq])
        for actual, (_before, pred_p, _after) in zip(seq, traced):
            y_true.append(actual)
            y_prob.append(pred_p)

    y_pred = [1 if p >= 0.5 else 0 for p in y_prob]
    return {
        "total_interactions": int(len(y_true)),
        "next_step_accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "next_step_roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
    }
