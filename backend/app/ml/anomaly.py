"""
Caregiver activity anomaly detection using IsolationForest.
Flags unusual patterns: odd login times, 0 residents served, no notes for days, etc.
"""
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

import numpy as np
from sklearn.ensemble import IsolationForest

from app.models.tracking import CaregiverSession, CaregiverActivity
from app.models.user import User
from app.utils.audit import log_audit

logger = logging.getLogger("careiq.ml.anomaly")


def detect_anomalies(
    tenant_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    contamination: float = 0.1,
) -> list[dict]:
    """Run IsolationForest on caregiver activity features to detect anomalies.
    
    Features per caregiver per day:
    - login_hour: hour of first login
    - session_duration_hours: total hours logged in
    - residents_served: distinct residents interacted with
    - notes_added: number of notes created
    - ai_queries: number of AI queries made
    - avg_time_per_resident: average seconds spent per resident
    """
    now = datetime.now(timezone.utc)
    if date_to:
        end_date = datetime.strptime(date_to, "%Y-%m-%d").date()
    else:
        end_date = now.date()

    if date_from:
        start_date = datetime.strptime(date_from, "%Y-%m-%d").date()
    else:
        start_date = end_date - timedelta(days=30)

    # Get all caregivers for this tenant
    caregivers = User.objects.filter(tenant_id=tenant_id, role="caregiver", is_active=True)
    if not caregivers.exists():
        return []

    # Build feature matrix: one row per caregiver per day
    features = []
    labels = []  # (caregiver_id, date) tuples

    current_date = start_date
    while current_date <= end_date:
        for caregiver in caregivers:
            # Sessions for this day
            sessions = CaregiverSession.objects.filter(
                user=caregiver,
                tenant_id=tenant_id,
                login_at__date=current_date,
            )

            # Activities for this day
            activities = CaregiverActivity.objects.filter(
                user=caregiver,
                tenant_id=tenant_id,
                timestamp__date=current_date,
            )

            if not sessions.exists() and not activities.exists():
                continue

            # Feature extraction
            first_login = sessions.order_by("login_at").first()
            login_hour = first_login.login_at.hour if first_login else 0

            total_duration = 0
            for s in sessions:
                if s.logout_at:
                    total_duration += (s.logout_at - s.login_at).total_seconds() / 3600
                else:
                    total_duration += (now - s.login_at).total_seconds() / 3600

            residents_served = activities.values("resident_id").distinct().count()
            notes_added = activities.filter(action_type="note_added").count()
            ai_queries = activities.filter(action_type="ai_query").count()

            total_time = sum(a.duration_seconds for a in activities if a.duration_seconds)
            avg_time = total_time / max(residents_served, 1)

            features.append([
                login_hour,
                total_duration,
                residents_served,
                notes_added,
                ai_queries,
                avg_time,
            ])
            labels.append((str(caregiver.id), caregiver.full_name, str(current_date)))

        current_date += timedelta(days=1)

    if len(features) < 5:
        logger.info("Not enough data points for anomaly detection")
        return []

    # Run IsolationForest
    X = np.array(features)
    model = IsolationForest(
        contamination=contamination,
        random_state=42,
        n_estimators=100,
    )
    predictions = model.fit_predict(X)
    scores = model.decision_function(X)

    # Collect anomalies
    anomalies = []
    for i, pred in enumerate(predictions):
        if pred == -1:  # Anomaly
            caregiver_id, caregiver_name, date_str = labels[i]
            feature_values = features[i]

            reasons = _explain_anomaly(feature_values)

            anomaly = {
                "caregiver_id": caregiver_id,
                "caregiver_name": caregiver_name,
                "date": date_str,
                "anomaly_score": round(float(scores[i]), 4),
                "features": {
                    "login_hour": feature_values[0],
                    "session_duration_hours": round(feature_values[1], 2),
                    "residents_served": int(feature_values[2]),
                    "notes_added": int(feature_values[3]),
                    "ai_queries": int(feature_values[4]),
                    "avg_time_per_resident_seconds": round(feature_values[5], 2),
                },
                "reasons": reasons,
            }
            anomalies.append(anomaly)

            # Log to audit
            log_audit(
                tenant_id=tenant_id,
                user_id=None,
                action_type="ml_anomaly_flag",
                entity_type="user",
                entity_id=caregiver_id,
                after_json=anomaly,
            )

    return sorted(anomalies, key=lambda x: x["anomaly_score"])


def _explain_anomaly(features: list) -> list[str]:
    """Generate human-readable explanations for anomalous features."""
    reasons = []
    login_hour, duration, residents, notes, ai_queries, avg_time = features

    if login_hour < 5 or login_hour > 22:
        reasons.append(f"Unusual login time: {int(login_hour):02d}:00")
    if residents == 0 and duration > 1:
        reasons.append(f"No residents served during {duration:.1f}h shift")
    if notes == 0 and residents > 0:
        reasons.append(f"No notes added despite serving {int(residents)} residents")
    if duration > 14:
        reasons.append(f"Unusually long session: {duration:.1f} hours")
    if duration < 0.5 and residents > 3:
        reasons.append(f"Very short session ({duration:.1f}h) with {int(residents)} residents")
    if ai_queries > 50:
        reasons.append(f"Unusually high AI usage: {int(ai_queries)} queries")

    if not reasons:
        reasons.append("Unusual combination of activity patterns")

    return reasons
