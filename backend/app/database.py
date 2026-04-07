"""
CareIQ Database -- Django ORM setup for use within FastAPI.
Handles Django initialization and provides async-compatible database utilities.
"""
import os
import django
from contextlib import contextmanager
from django.db import connection


def setup_django() -> None:
    """Initialize Django ORM. Must be called before any model imports."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "app.django_settings")
    django.setup()


def set_tenant_context(tenant_id: str) -> None:
    """Set the current tenant_id in the PostgreSQL session for RLS enforcement."""
    with connection.cursor() as cursor:
        cursor.execute("SET app.current_tenant_id = %s", [str(tenant_id)])


def clear_tenant_context() -> None:
    """Clear the tenant context after request completes."""
    with connection.cursor() as cursor:
        cursor.execute("RESET app.current_tenant_id")


@contextmanager
def tenant_context(tenant_id: str):
    """Context manager for tenant-scoped database operations."""
    set_tenant_context(tenant_id)
    try:
        yield
    finally:
        clear_tenant_context()


def apply_rls_policies() -> None:
    """Apply Row-Level Security policies to all tenant-scoped tables.
    Called during migration or app startup."""
    tables_with_rls = [
        "app_carehome",
        "app_user",
        "app_resident",
        "app_residentmedical",
        "app_residentpreferences",
        "app_residentmeals",
        "app_residentmedicationsschedule",
        "app_residentlifestyle",
        "app_residentnote",
        "app_caregiversession",
        "app_caregiveractivity",
        "app_auditlog",
        "app_aiquerylog",
        "app_backup",
    ]
    with connection.cursor() as cursor:
        for table in tables_with_rls:
            cursor.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            cursor.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
            policy_name = f"{table}_tenant_isolation"
            cursor.execute(f"DROP POLICY IF EXISTS {policy_name} ON {table}")
            cursor.execute(
                f"CREATE POLICY {policy_name} ON {table} "
                f"USING (tenant_id = current_tenant_id()) "
                f"WITH CHECK (tenant_id = current_tenant_id())"
            )
