"""
ML router -- anomaly detection and coverage scoring endpoints.
"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.middleware.auth import require_admin
from app.ml.anomaly import detect_anomalies
from app.ml.coverage import calculate_coverage_scores

logger = logging.getLogger("careiq.ml_router")

router = APIRouter(prefix="/ml")


@router.get("/anomalies")
async def get_anomalies(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    admin: dict = Depends(require_admin),
):
    """Get caregiver activity anomaly flags."""
    anomalies = detect_anomalies(
        tenant_id=admin["tenant_id"],
        date_from=date_from,
        date_to=date_to,
    )
    return {"anomalies": anomalies}


@router.get("/coverage")
async def get_coverage(
    date: Optional[str] = Query(None),
    admin: dict = Depends(require_admin),
):
    """Get resident care coverage scores."""
    scores = calculate_coverage_scores(
        tenant_id=admin["tenant_id"],
        target_date=date,
    )
    return {"scores": scores}
