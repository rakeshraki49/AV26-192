"""
PedSafe AI — Random-Forest Risk Model
Trains a classifier on synthetic Bengaluru intersection data and exposes
a predict() function used by the Streamlit dashboard.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import warnings
warnings.filterwarnings("ignore")


# ── Feature columns used by the model ──────────────────────────────────────────
FEATURE_COLS = [
    "sidewalk_width",
    "crossing_width",
    "road_width",
    "traffic_intensity",
    "has_footpath",
    "has_crossing",
    "has_signals",
    "has_lighting",
    "has_ramp",
    "has_tactile",
    "green_cover_pct",
    "vehicle_speed",
    "intersection_complexity",
    "sidewalk_continuity",
    "num_lanes",
    "accident_history",
    "near_school_hospital",
]

LABEL_MAP = {0: "LOW RISK", 1: "MEDIUM RISK", 2: "HIGH RISK"}
LABEL_COLOR = {0: "#22c55e", 1: "#f59e0b", 2: "#ef4444"}


def _danger_to_label(score: float) -> int:
    if score >= 7.0:
        return 2
    elif score >= 4.5:
        return 1
    return 0


def _build_training_set(df: pd.DataFrame):
    """
    Augment the real 30-row dataset with synthetic variations
    to get a richer training corpus (~500 rows).
    """
    rows = []
    np.random.seed(99)

    for _ in range(500):
        base = df.sample(1).iloc[0].to_dict()
        # add small gaussian noise to continuous features
        for col in ["sidewalk_width", "crossing_width", "road_width",
                    "traffic_intensity", "green_cover_pct", "vehicle_speed",
                    "intersection_complexity", "sidewalk_continuity"]:
            base[col] = max(0, base[col] + np.random.normal(0, base[col] * 0.15))

        # randomly flip boolean features
        for col in ["has_footpath", "has_crossing", "has_signals",
                    "has_lighting", "has_ramp", "has_tactile"]:
            if np.random.random() < 0.2:
                base[col] = 1 - base[col]

        base["num_lanes"] = int(np.clip(
            base["num_lanes"] + np.random.choice([-1, 0, 1]), 2, 8))
        base["accident_history"] = int(np.clip(
            base["accident_history"] + np.random.randint(-3, 4), 0, 20))

        # Recompute danger for this synthetic row
        danger = (
            (1 - base["has_footpath"])          * 1.5 +
            (1 - base["has_crossing"])           * 1.2 +
            (1 - base["has_signals"])            * 1.0 +
            (1 - base["has_lighting"])           * 0.8 +
            base["traffic_intensity"]            * 1.5 +
            (base["vehicle_speed"] / 70)         * 1.2 +
            base["intersection_complexity"]      * 1.0 +
            (base["accident_history"] / 20)      * 1.3
        )
        danger = max(0, min(10, danger / 9.5 * 10))
        base["danger_score"] = round(danger, 2)
        base["label"] = _danger_to_label(danger)
        rows.append(base)

    return pd.DataFrame(rows)


class PedSafeModel:
    """
    Wraps a Random Forest classifier for pedestrian danger prediction.
    Also stores feature importances for Explainable-AI display.
    """

    def __init__(self):
        self.clf = RandomForestClassifier(
            n_estimators=200,
            max_depth=8,
            min_samples_leaf=3,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        )
        self.scaler = StandardScaler()
        self.feature_importances_ = None
        self.trained = False

    def train(self, df: pd.DataFrame):
        train_df = _build_training_set(df)
        X = train_df[FEATURE_COLS].astype(float)
        y = train_df["label"]

        X_tr, X_te, y_tr, y_te = train_test_split(
            X, y, test_size=0.2, stratify=y, random_state=42
        )
        Xs_tr = self.scaler.fit_transform(X_tr)
        Xs_te = self.scaler.transform(X_te)

        self.clf.fit(Xs_tr, y_tr)
        self.feature_importances_ = dict(
            zip(FEATURE_COLS, self.clf.feature_importances_)
        )
        self.trained = True

        preds = self.clf.predict(Xs_te)
        report = classification_report(y_te, preds,
                                       target_names=list(LABEL_MAP.values()),
                                       output_dict=True)
        return report

    def predict_row(self, row: pd.Series) -> dict:
        """
        Returns: label_int, label_str, confidence, feature contributions (SHAP-lite).
        """
        if not self.trained:
            raise RuntimeError("Model not trained yet.")

        X = np.array([[row[c] for c in FEATURE_COLS]], dtype=float)
        Xs = self.scaler.transform(X)
        label_int  = int(self.clf.predict(Xs)[0])
        proba      = self.clf.predict_proba(Xs)[0]
        confidence = round(float(max(proba)) * 100, 1)

        # ── Simple local feature attribution (perturbation-based) ──────────────
        contributions = {}
        baseline_proba = proba[label_int]
        for idx, col in enumerate(FEATURE_COLS):
            perturbed = Xs.copy()
            perturbed[0, idx] = 0
            p2 = self.clf.predict_proba(perturbed)[0][label_int]
            contributions[col] = round(float(baseline_proba - p2), 4)

        # Sort by absolute impact
        contributions = dict(sorted(
            contributions.items(), key=lambda x: abs(x[1]), reverse=True
        ))

        return {
            "label_int":     label_int,
            "label_str":     LABEL_MAP[label_int],
            "color":         LABEL_COLOR[label_int],
            "confidence":    confidence,
            "probabilities": {LABEL_MAP[i]: round(float(p) * 100, 1)
                              for i, p in enumerate(proba)},
            "contributions": contributions,
        }

    def predict_df(self, df: pd.DataFrame) -> pd.DataFrame:
        """Batch-predict labels for all rows in df."""
        X = df[FEATURE_COLS].astype(float)
        Xs = self.scaler.transform(X)
        df = df.copy()
        df["ai_label_int"] = self.clf.predict(Xs)
        df["ai_label"]     = df["ai_label_int"].map(LABEL_MAP)
        probas             = self.clf.predict_proba(Xs)
        df["ai_confidence"]= (probas.max(axis=1) * 100).round(1)
        return df

    def get_top_features(self, n: int = 8) -> list[dict]:
        if self.feature_importances_ is None:
            return []
        sorted_f = sorted(
            self.feature_importances_.items(), key=lambda x: x[1], reverse=True
        )[:n]
        return [{"feature": k, "importance": round(v * 100, 2)}
                for k, v in sorted_f]
