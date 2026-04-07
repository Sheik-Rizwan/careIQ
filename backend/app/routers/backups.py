"""
Backups router -- backup management (admin only).
"""
import logging
import os

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse

from app.middleware.auth import require_admin
from app.models.backup import Backup

logger = logging.getLogger("careiq.backups_router")

router = APIRouter(prefix="/backups")


@router.get("")
async def list_backups(admin: dict = Depends(require_admin)):
    """List all backups for the tenant."""
    backups = Backup.objects.filter(tenant_id=admin["tenant_id"]).order_by("-created_at")[:100]
    return {
        "backups": [
            {
                "id": str(b.id),
                "backup_type": b.backup_type,
                "file_path": b.file_path,
                "s3_key": b.s3_key,
                "size_bytes": b.size_bytes,
                "size_mb": round(b.size_bytes / (1024 * 1024), 2) if b.size_bytes else 0,
                "status": b.status,
                "error_message": b.error_message,
                "created_at": b.created_at.isoformat(),
            }
            for b in backups
        ],
    }


@router.post("/trigger")
async def trigger_backup(admin: dict = Depends(require_admin)):
    """Manually trigger a database backup."""
    try:
        from app.tasks.backup import run_database_backup
        run_database_backup.delay(admin["tenant_id"])
        return {"message": "Backup triggered successfully", "status": "pending"}
    except Exception as e:
        logger.error(f"Failed to trigger backup: {e}")
        raise HTTPException(status_code=500, detail="Failed to trigger backup")


@router.get("/{backup_id}/download")
async def download_backup(
    backup_id: str,
    admin: dict = Depends(require_admin),
):
    """Download a SQLite backup file."""
    try:
        backup = Backup.objects.get(
            id=backup_id,
            tenant_id=admin["tenant_id"],
            backup_type="sqlite",
        )
    except Backup.DoesNotExist:
        raise HTTPException(status_code=404, detail="Backup not found")

    if not backup.file_path or not os.path.exists(backup.file_path):
        raise HTTPException(status_code=404, detail="Backup file not found on disk")

    return FileResponse(
        path=backup.file_path,
        filename=os.path.basename(backup.file_path),
        media_type="application/x-sqlite3",
    )
