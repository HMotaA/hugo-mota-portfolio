"""Leak alarm: check that synthetic soft data does not predict the real outcome."""

from math import sqrt
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

HARD_CATEGORICAL: list[str] = ["job", "marital", "education", "default", "housing", "loan", "poutcome"]
HARD_NUMERIC: list[str] = ["age", "previous", "never_contacted"]
SOFT_NUMERIC: list[str] = ["income_eur", "buffer_months", "digital", "literacy", "liquidity_need", "trust",
                            "app_logins_month", "payday_dom",
                            # v0.7 financial background and v0.8 caution: every synthetic attribute is tested
                            "mortgage_eur", "personal_loan_eur", "has_card", "revolving", "card_balance_eur",
                            "card_min_payment_eur", "debt_to_income", "late_payments_12m", "n_debts",
                            "caution", "caution_visible"]
SOFT_CATEGORICAL: list[str] = ["pay_calendar", "active_hours", "why_short", "caution_tier", "caution_tier_visible"]
N_FOLDS: int = 5


def hard_features(inputs: pd.DataFrame) -> pd.DataFrame:
    """Extract numeric feature matrix from hard (observable) inputs."""
    return pd.concat(
        [inputs[HARD_NUMERIC].astype(float), pd.get_dummies(inputs[HARD_CATEGORICAL], dtype=float)],
        axis=1,
    ).reset_index(drop=True)


def soft_features(traits: pd.DataFrame) -> pd.DataFrame:
    """Extract numeric feature matrix from synthetic soft traits."""
    return pd.concat(
        [traits[SOFT_NUMERIC].astype(float).fillna(-1.0), pd.get_dummies(traits[SOFT_CATEGORICAL], dtype=float)],
        axis=1,
    ).reset_index(drop=True)


def _forest(seed: int) -> RandomForestClassifier:
    """Return a configured Random Forest classifier."""
    return RandomForestClassifier(
        n_estimators=300, min_samples_leaf=20, max_features="sqrt",
        random_state=seed, n_jobs=-1,
    )


def leak_alarm(
    inputs: pd.DataFrame, traits: pd.DataFrame, y: np.ndarray, seed: int = 0,
    note_counts: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Run cross-validated leak check comparing hard-only vs. hard+soft AUC. Soft includes every synthetic trait and,
    when given, what the CRM notes reveal (counts per category)."""
    hard = hard_features(inputs)
    parts = [hard, soft_features(traits)] + ([note_counts.reset_index(drop=True)] if note_counts is not None else [])
    both = pd.concat(parts, axis=1).reset_index(drop=True)
    y_int = y.astype(int)

    folds = StratifiedKFold(N_FOLDS, shuffle=True, random_state=seed)
    auc_hard: list[float] = []
    auc_hard_soft: list[float] = []

    for train, test in folds.split(hard, y_int):
        hard_model = _forest(seed)
        hard_model.fit(hard.iloc[train], y_int[train])
        auc_hard.append(float(roc_auc_score(y_int[test], hard_model.predict_proba(hard.iloc[test])[:, 1])))

        both_model = _forest(seed)
        both_model.fit(both.iloc[train], y_int[train])
        auc_hard_soft.append(float(roc_auc_score(y_int[test], both_model.predict_proba(both.iloc[test])[:, 1])))

    diff = np.array(auc_hard_soft) - np.array(auc_hard)
    mean_diff = float(diff.mean())
    half_width = stats.t.ppf(0.975, N_FOLDS - 1) * diff.std(ddof=1) / sqrt(N_FOLDS)
    lo_95 = mean_diff - half_width
    hi_95 = mean_diff + half_width

    return {
        "auc_hard": auc_hard,
        "auc_hard_soft": auc_hard_soft,
        "mean_difference": mean_diff,
        "lo_95": lo_95,
        "hi_95": hi_95,
        "passed": bool(lo_95 <= 0.0),
    }
