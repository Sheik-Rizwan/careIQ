"""
Backup Celery tasks -- database, SQLite, and snapshot backups.
"""
import gzip
import json
import logging
import os
import sqlite3
import subprocess
from datetime import datetime, timezone, timedelta

from app.tasks.celery_app import celery_app
from app.config import get_settings
from app.models.backup import Backup, BackupType, BackupStatus
from app.models.tenant import Tenant

logger = logging.getLogger("careiq.tasks.backup")
settings = get_settings()


@celery_app.task(name="app.tasks.backup.run_all_tenant_backups")
def run_all_tenant_backups() -> dict:
    """Run database and SQLite backups for all tenants."""
    tenants = Tenant.objects.filter(status="active")
    results = {}
    for tenant in tenants:
        tenant_id = str(tenant.id)
        try:
            run_database_backup(tenant_id)
            run_sqlite_backup(tenant_id)
            results[tenant_id] = "success"
        except Exception as e:
            results[tenant_id] = f"failed: {e}"
            logger.error(f"Backup failed for tenant {tenant_id}: {e}")
            _send_backup_failure_alert(tenant, str(e))
    return results


@celery_app.task(name="app.tasks.backup.run_database_backup", bind=True, max_retries=2)
def run_database_backup(self, tenant_id: str) -> dict:
    """Layer 1: pg_dump → compress → upload to S3."""
    now = datetime.now(timezone.utc)
    date_str = now.strftime("%Y-%m-%d")
    timestamp = now.strftime("%H%M%S")

    # Create backup record
    backup = Backup.objects.create(
        tenant_id=tenant_id,
        backup_type=BackupType.DATABASE,
        status=BackupStatus.IN_PROGRESS,
    )

    try:
        # pg_dump
        dump_dir = os.path.join(settings.backup_local_path, tenant_id, date_str)
        os.makedirs(dump_dir, exist_ok=True)
        dump_file = os.path.join(dump_dir, f"{timestamp}.sql")
        gz_file = f"{dump_file}.gz"

        cmd = [
            "pg_dump",
            f"--dbname=postgresql://{settings.postgres_user}:{settings.postgres_password}"
            f"@{settings.postgres_host}:{settings.postgres_port}/{settings.postgres_db}",
            "--format=plain",
            f"--file={dump_file}",
        ]
        subprocess.run(cmd, check=True, capture_output=True, timeout=600)

        # Compress
        with open(dump_file, "rb") as f_in:
            with gzip.open(gz_file, "wb") as f_out:
                f_out.write(f_in.read())
        os.remove(dump_file)

        file_size = os.path.getsize(gz_file)
        s3_key = f"backups/{tenant_id}/{date_str}/{timestamp}.sql.gz"

        # Upload to S3
        _upload_to_s3(gz_file, s3_key)

        # Update backup record
        backup.file_path = gz_file
        backup.s3_key = s3_key
        backup.size_bytes = file_size
        backup.status = BackupStatus.COMPLETED
        backup.save()

        # Clean up old backups (keep last 30 days)
        _cleanup_old_backups(tenant_id, BackupType.DATABASE, settings.backup_retention_days)

        logger.info(f"Database backup completed for tenant {tenant_id}: {gz_file}")
        return {"status": "success", "file": gz_file, "size": file_size}

    except Exception as e:
        backup.status = BackupStatus.FAILED
        backup.error_message = str(e)
        backup.save()
        logger.error(f"Database backup failed for tenant {tenant_id}: {e}")
        raise self.retry(exc=e, countdown=300)


@celery_app.task(name="app.tasks.backup.run_sqlite_backup", bind=True, max_retries=2)
def run_sqlite_backup(self, tenant_id: str) -> dict:
    """Layer 2: Export all tenant tables to a local SQLite file."""
    now = datetime.now(timezone.utc)
    date_str = now.strftime("%Y-%m-%d")

    backup = Backup.objects.create(
        tenant_id=tenant_id,
        backup_type=BackupType.SQLITE,
        status=BackupStatus.IN_PROGRESS,
    )

    try:
        sqlite_dir = os.path.join(settings.backup_local_path, tenant_id, date_str)
        os.makedirs(sqlite_dir, exist_ok=True)
        sqlite_path = os.path.join(sqlite_dir, "careiq_backup.sqlite")

        # Create SQLite database and copy tables
        conn = sqlite3.connect(sqlite_path)
        cursor = conn.cursor()

        # Export residents
        from app.models.resident import Resident, ResidentMedical, ResidentPreferences
        _export_model_to_sqlite(cursor, "residents", Resident.objects.filter(tenant_id=tenant_id))
        _export_model_to_sqlite(cursor, "resident_medical", ResidentMedical.objects.filter(tenant_id=tenant_id))
        _export_model_to_sqlite(cursor, "resident_preferences", ResidentPreferences.objects.filter(tenant_id=tenant_id))

        # Export notes
        from app.models.notes import ResidentNote
        _export_model_to_sqlite(cursor, "resident_notes", ResidentNote.objects.filter(tenant_id=tenant_id))

        # Export users
        from app.models.user import User
        _export_model_to_sqlite(cursor, "users", User.objects.filter(tenant_id=tenant_id))

        conn.commit()
        conn.close()

        file_size = os.path.getsize(sqlite_path)

        backup.file_path = sqlite_path
        backup.size_bytes = file_size
        backup.status = BackupStatus.COMPLETED
        backup.save()

        logger.info(f"SQLite backup completed for tenant {tenant_id}: {sqlite_path}")
        return {"status": "success", "file": sqlite_path, "size": file_size}

    except Exception as e:
        backup.status = BackupStatus.FAILED
        backup.error_message = str(e)
        backup.save()
        logger.error(f"SQLite backup failed for tenant {tenant_id}: {e}")
        raise self.retry(exc=e, countdown=300)


@celery_app.task(name="app.tasks.backup.snapshot_resident")
def snapshot_resident(resident_id: str, tenant_id: str) -> dict:
    """Layer 3: Save JSON snapshot of entire resident profile to S3."""
    try:
        from app.models.resident import (
            Resident, ResidentMedical, ResidentPreferences,
            ResidentMeals, ResidentMedicationsSchedule, ResidentLifestyle,
        )
        from app.models.notes import ResidentNote

        resident = Resident.objects.get(id=resident_id, tenant_id=tenant_id)
        now = datetime.now(timezone.utc)
        timestamp = now.strftime("%Y%m%d_%H%M%S")

        snapshot = {
            "resident_id": str(resident.id),
            "tenant_id": tenant_id,
            "snapshot_at": now.isoformat(),
            "personal": {
                "first_name": resident.first_name,
                "last_name": resident.last_name,
                "dob": str(resident.dob),
                "gender": resident.gender,
                "room_number": resident.room_number,
                "status": resident.status,
            },
        }

        # Medical
        try:
            med = ResidentMedical.objects.get(resident=resident)
            snapshot["medical"] = {
                "conditions": med.conditions,
                "medications": med.medications,
                "allergies": med.allergies,
                "gp_name": med.gp_name,
                "care_instructions": med.care_instructions,
            }
        except ResidentMedical.DoesNotExist:
            snapshot["medical"] = None

        # Preferences
        try:
            pref = ResidentPreferences.objects.get(resident=resident)
            snapshot["preferences"] = {
                "food_likes": pref.food_likes,
                "food_dislikes": pref.food_dislikes,
                "dietary_flags": pref.dietary_flags,
                "daily_routine": pref.daily_routine,
            }
        except ResidentPreferences.DoesNotExist:
            snapshot["preferences"] = None

        # Lifestyle
        try:
            life = ResidentLifestyle.objects.get(resident=resident)
            snapshot["lifestyle"] = {
                "hobbies": life.hobbies,
                "personality_traits": life.personality_traits,
                "life_history": life.life_history,
                "emotional_triggers": life.emotional_triggers,
            }
        except ResidentLifestyle.DoesNotExist:
            snapshot["lifestyle"] = None

        # Recent notes
        notes = ResidentNote.objects.filter(resident=resident).order_by("-created_at")[:20]
        snapshot["notes"] = [
            {
                "note_text": n.note_text,
                "is_critical": n.is_critical,
                "created_at": n.created_at.isoformat(),
            }
            for n in notes
        ]

        # Upload to S3
        s3_key = f"snapshots/{tenant_id}/{resident_id}/{timestamp}.json"
        snapshot_json = json.dumps(snapshot, indent=2, default=str)

        _upload_json_to_s3(snapshot_json, s3_key)

        # Clean up old snapshots (keep last N versions)
        _cleanup_old_snapshots(tenant_id, resident_id, settings.backup_snapshot_versions)

        logger.info(f"Snapshot saved for resident {resident_id}: {s3_key}")
        return {"status": "success", "s3_key": s3_key}

    except Exception as e:
        logger.error(f"Snapshot failed for resident {resident_id}: {e}")
        return {"status": "failed", "error": str(e)}


def _export_model_to_sqlite(cursor: sqlite3.Cursor, table_name: str, queryset) -> None:
    """Export a Django queryset to a SQLite table."""
    items = list(queryset.values())
    if not items:
        return

    columns = list(items[0].keys())
    col_defs = ", ".join(f'"{c}" TEXT' for c in columns)
    cursor.execute(f"CREATE TABLE IF NOT EXISTS {table_name} ({col_defs})")

    placeholders = ", ".join("?" for _ in columns)
    for item in items:
        values = [str(item[c]) if item[c] is not None else None for c in columns]
        cursor.execute(f"INSERT INTO {table_name} VALUES ({placeholders})", values)


def _upload_to_s3(file_path: str, s3_key: str) -> None:
    """Upload a file to S3/R2."""
    try:
        import boto3
        client_kwargs = {
            "aws_access_key_id": settings.aws_access_key_id,
            "aws_secret_access_key": settings.aws_secret_access_key,
            "region_name": settings.s3_region,
        }
        if settings.s3_endpoint_url:
            client_kwargs["endpoint_url"] = settings.s3_endpoint_url

        s3 = boto3.client("s3", **client_kwargs)
        s3.upload_file(file_path, settings.s3_bucket_name, s3_key)
        logger.info(f"Uploaded to S3: {s3_key}")
    except Exception as e:
        logger.warning(f"S3 upload failed (file kept locally): {e}")


def _upload_json_to_s3(json_content: str, s3_key: str) -> None:
    """Upload JSON content directly to S3."""
    try:
        import boto3
        client_kwargs = {
            "aws_access_key_id": settings.aws_access_key_id,
            "aws_secret_access_key": settings.aws_secret_access_key,
            "region_name": settings.s3_region,
        }
        if settings.s3_endpoint_url:
            client_kwargs["endpoint_url"] = settings.s3_endpoint_url

        s3 = boto3.client("s3", **client_kwargs)
        s3.put_object(
            Bucket=settings.s3_bucket_name,
            Key=s3_key,
            Body=json_content.encode(),
            ContentType="application/json",
        )
    except Exception as e:
        logger.warning(f"S3 JSON upload failed: {e}")


def _cleanup_old_backups(tenant_id: str, backup_type: str, retention_days: int) -> None:
    """Delete backups older than retention period."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
    old_backups = Backup.objects.filter(
        tenant_id=tenant_id,
        backup_type=backup_type,
        created_at__lt=cutoff,
    )
    for backup in old_backups:
        if backup.file_path and os.path.exists(backup.file_path):
            os.remove(backup.file_path)
    old_backups.delete()


def _cleanup_old_snapshots(tenant_id: str, resident_id: str, keep_versions: int) -> None:
    """Keep only the latest N snapshot versions."""
    snapshots = Backup.objects.filter(
        tenant_id=tenant_id,
        backup_type=BackupType.SNAPSHOT,
    ).order_by("-created_at")

    # Simple approach: delete snapshots beyond keep_versions
    to_delete = list(snapshots[keep_versions:])
    for s in to_delete:
        s.delete()


def _send_backup_failure_alert(tenant, error: str) -> None:
    """Alert admin when backup fails."""
    from app.models.user import User
    from app.utils.email import send_backup_failure_alert

    admins = User.objects.filter(
        tenant=tenant, role="care_home_admin", is_active=True
    )
    for admin in admins:
        send_backup_failure_alert(admin.email, tenant.name, error)
