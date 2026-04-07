"""
ML Celery tasks -- scheduled anomaly detection and coverage scoring.
"""
import logging
from app.tasks.celery_app import celery_app

logger = logging.getLogger("careiq.tasks.ml")


@celery_app.task(name="app.tasks.ml.run_anomaly_detection")
def run_anomaly_detection() -> dict:
    """Run anomaly detection across all active tenants."""
    from app.models.tenant import Tenant
    from app.ml.anomaly import detect_anomalies

    tenants = Tenant.objects.filter(status="active")
    results = {}

    for tenant in tenants:
        tid = str(tenant.id)
        try:
            anomalies = detect_anomalies(tid)
            results[tid] = {
                "anomalies_found": len(anomalies),
                "status": "success",
            }
            if anomalies:
                logger.warning(
                    f"Found {len(anomalies)} anomalies for tenant {tenant.name}"
                )
        except Exception as e:
            results[tid] = {"status": "failed", "error": str(e)}
            logger.error(f"Anomaly detection failed for tenant {tid}: {e}")

    return results


@celery_app.task(name="app.tasks.ml.run_coverage_scoring")
def run_coverage_scoring() -> dict:
    """Run coverage scoring across all active tenants."""
    from app.models.tenant import Tenant
    from app.ml.coverage import calculate_coverage_scores

    tenants = Tenant.objects.filter(status="active")
    results = {}

    for tenant in tenants:
        tid = str(tenant.id)
        try:
            scores = calculate_coverage_scores(tid)
            # Count alerts
            alerts = [s for s in scores if s["alert"]]
            results[tid] = {
                "residents_scored": len(scores),
                "alerts": len(alerts),
                "status": "success",
            }
            if alerts:
                logger.warning(
                    f"{len(alerts)} residents with low coverage in tenant {tenant.name}"
                )
                _notify_low_coverage_alerts(tid, alerts)
        except Exception as e:
            results[tid] = {"status": "failed", "error": str(e)}
            logger.error(f"Coverage scoring failed for tenant {tid}: {e}")

    return results


def _notify_low_coverage_alerts(tenant_id: str, alerts: list) -> None:
    """Notify admins about residents with low coverage scores."""
    from app.models.user import User
    from app.utils.email import send_email

    admins = User.objects.filter(
        tenant_id=tenant_id, role="care_home_admin", is_active=True
    )

    resident_list = "\n".join(
        f"• {a['resident_name']} (Room {a['room_number']}): "
        f"Score {a['score']}/100, last seen {a['hours_since_last_activity']}h ago"
        for a in alerts[:10]
    )

    for admin in admins:
        send_email(
            to_email=admin.email,
            subject=f"CareIQ Alert: {len(alerts)} residents need attention",
            html_content=f"""
            <div style="font-family: 'Inter', Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <div style="background: #FFA726; padding: 30px; border-radius: 16px 16px 0 0;">
                    <h2 style="color: white; margin: 0;">⚠️ Coverage Alert</h2>
                </div>
                <div style="background: #f8f9fa; padding: 30px; border-radius: 0 0 16px 16px;">
                    <p>{len(alerts)} residents have low care coverage scores:</p>
                    <pre style="background: white; padding: 16px; border-radius: 8px;">{resident_list}</pre>
                    <p>Please check on these residents as soon as possible.</p>
                </div>
            </div>
            """,
        )
