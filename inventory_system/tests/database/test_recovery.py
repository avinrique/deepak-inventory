"""app.database.recovery against a live PostgreSQL — the Owner's way back in
when nobody is left who can use UserService.reset_password."""
from decimal import Decimal  # noqa: F401

import pytest

from app.database import bootstrap
from app.database.recovery import ACTION, RecoveryError, WeakPasswordError, reset_owner_password
from app.database.session import get_session
from app.models import AuditLog, Organization, Role, User, UserOrganization
from app.security.passwords import hash_password, verify_password


@pytest.fixture()
def owner(live_db):
    bootstrap.seed_catalog()
    bootstrap.create_first_owner(organization_name="Garment", full_name="Santosh",
                                 email="Santosh@Garment.in", password="OldPassw0rd")
    return "santosh@garment.in"


def _hash(email):
    with get_session() as db:
        return db.query(User).filter_by(email=email).one().hashed_password


def test_owner_password_is_replaced_and_audited(owner):
    reset_owner_password("  SANTOSH@garment.in ", "NewPassw0rd!")

    assert verify_password("NewPassw0rd!", _hash(owner))
    assert not verify_password("OldPassw0rd", _hash(owner))
    with get_session() as db:
        entry = db.query(AuditLog).filter_by(action=ACTION).one()
        assert entry.actor_email == owner
        assert "NewPassw0rd" not in str(entry.changes)
        assert db.query(User).filter_by(email=owner).one().must_change_password is False


def test_unknown_email_is_refused(owner):
    with pytest.raises(RecoveryError, match="No account"):
        reset_owner_password("nobody@example.com", "NewPassw0rd!")


def test_a_non_owner_cannot_be_reset_this_way(owner):
    with get_session() as db:
        org = db.query(Organization).one()
        role = db.query(Role).filter(Role.name != "OWNER").first()
        user = User(email="clerk@garment.in", username="clerk", full_name="Clerk",
                    hashed_password=hash_password("ClerkPassw0rd"), is_active=True)
        db.add(user)
        db.flush()
        db.add(UserOrganization(user_id=user.id, organization_id=org.id, role_id=role.id))
    before = _hash("clerk@garment.in")

    with pytest.raises(RecoveryError, match="not an Owner"):
        reset_owner_password("clerk@garment.in", "NewPassw0rd!")
    assert _hash("clerk@garment.in") == before


def test_weak_password_is_refused_and_changes_nothing(owner):
    before = _hash(owner)

    with pytest.raises(WeakPasswordError):
        reset_owner_password(owner, "short")
    assert _hash(owner) == before
