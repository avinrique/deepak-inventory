"""Shared helper for translating a database-level constraint violation into
a specific domain exception. Used by repositories (category/brand/unit
today) whose uniqueness is enforced only by a DB index — no application-
level pre-check exists — so a caller must be told the write failed
*because of that specific constraint*, not any IntegrityError under the sun
(a NOT NULL or CHECK violation on the same insert should not be reported as
"already exists").
"""
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError


def constraint_name(exc: IntegrityError) -> str | None:
    """Best-effort: the name of the constraint/index that actually failed,
    read from psycopg's diagnostics on the wrapped driver error. None if
    unavailable (a different driver, or a psycopg version without this
    attribute) — callers should treat that as "unknown, don't assume".
    """
    diag = getattr(exc.orig, "diag", None)
    return getattr(diag, "constraint_name", None) if diag is not None else None


def is_foreign_key_violation(exc: IntegrityError) -> bool:
    """SQLSTATE 23503: the row is still referenced from elsewhere."""
    return getattr(exc.orig, "sqlstate", None) == "23503"


def value_in_use(db, model, organization_id, value: str, *, column: str = "name",
                 exclude_id=None) -> bool:
    """Case-insensitive "is this name already taken in this organization".

    The unique indexes on these tables compare exactly, so "Shirts" and
    "shirts" would both be accepted by the database. This is the check that
    treats them as the same thing; the index stays as the backstop for two
    writers racing on an identical spelling.
    """
    query = db.query(model.id).filter(
        model.organization_id == organization_id,
        func.lower(getattr(model, column)) == value.strip().lower())
    if exclude_id is not None:
        query = query.filter(model.id != exclude_id)
    return query.first() is not None
