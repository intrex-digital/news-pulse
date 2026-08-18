"""DataLink business logic: create/update, connectivity test, credential export."""
from django.db import transaction
from django.utils import timezone

from apps.audit.utils import log_action
from apps.datalink.crypto import decrypt_secret
from apps.datalink.models import DataLinkConnection


@transaction.atomic
def create_connection(*, user, name, host, port, db_name, db_user, password,
                      enabled=True, description="") -> DataLinkConnection:
    conn = DataLinkConnection(
        name=name, host=host, port=port, db_name=db_name, db_user=db_user,
        enabled=enabled, description=description, created_by=user, updated_by=user,
    )
    conn.set_password(password)
    conn.save()
    log_action(action="create", entity_type="datalink", entity_id=conn.id,
               description=f"Created DataLink connection: {name}", request=None, actor=user)
    return conn


@transaction.atomic
def update_connection(conn: DataLinkConnection, *, user, password=None, **fields) -> DataLinkConnection:
    for key, value in fields.items():
        if value is not None:
            setattr(conn, key, value)
    if password:
        conn.set_password(password)
    conn.updated_by = user
    conn.save()
    log_action(action="update", entity_type="datalink", entity_id=conn.id,
               description=f"Updated DataLink connection: {conn.name}", changes=fields, request=None, actor=user)
    return conn


def test_connection(conn: DataLinkConnection) -> bool:
    """Attempt a real connection using the stored credentials.

    Updates ``last_sync_at`` / ``last_sync_error`` on the instance (not saved
    here — callers decide whether to persist). Raises on failure with detail.
    """
    import psycopg

    try:
        with psycopg.connect(
            host=conn.host,
            port=conn.port,
            dbname=conn.db_name,
            user=conn.db_user,
            password=conn.password,
            connect_timeout=5,
            sslmode="prefer",
        ) as pg_conn:
            with pg_conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
        conn.last_sync_at = timezone.now()
        conn.last_sync_error = ""
        return True
    except Exception as exc:  # noqa: BLE001 - surface any DB/network error to admin
        conn.last_sync_error = str(exc)[:500]
        raise


@transaction.atomic
def record_test_result(conn: DataLinkConnection, *, user, success: bool, error: str = "") -> None:
    conn.last_sync_at = timezone.now() if success else conn.last_sync_at
    conn.last_sync_error = "" if success else error
    conn.save(update_fields=["last_sync_at", "last_sync_error", "updated_at"])
    log_action(
        action="update", entity_type="datalink", entity_id=conn.id,
        description=f"Connectivity test {'succeeded' if success else 'failed'}: {conn.name}",
        request=None, actor=user,
    )


@transaction.atomic
def delete_connection(conn: DataLinkConnection, *, user) -> None:
    conn.soft_delete()
    conn.updated_by = user
    conn.save(update_fields=["updated_by"])
    log_action(action="delete", entity_type="datalink", entity_id=conn.id,
               description=f"Deleted DataLink connection: {conn.name}", request=None, actor=user)


def build_credential_sheet(conn: DataLinkConnection) -> dict:
    """Assemble the plain credential bundle for the CG DataLink server."""
    return {
        "name": conn.name,
        "host": conn.host,
        "port": conn.port,
        "database": conn.db_name,
        "user": conn.db_user,
        "password": conn.password,
        "sslmode": "prefer",
    }


def build_readonly_grant_sql(conn: DataLinkConnection) -> str:
    """SQL the DBA should run so the CG role is read-only on business tables."""
    return (
        f"-- Least-privilege read-only role for CG DataLink '{conn.name}'\n"
        f"GRANT USAGE ON SCHEMA public TO {conn.db_user};\n"
        f"GRANT SELECT ON ALL TABLES IN SCHEMA public TO {conn.db_user};\n"
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO {conn.db_user};\n"
    )
