"""Getting back into an installation whose Owner has forgotten their password.

Everything else that changes a password goes through UserService, which is
gated on a *logged-in* user holding ``users.reset_password`` -- so if the only
Owner is locked out there is nobody who can use it. This is the deliberate
way around that, reached only from ``--reset-owner-password`` on the machine
that holds the database. It is the same trust boundary as the database itself:
whoever can run the app as the Windows user that owns the saved connection
could already read that connection, so this adds a convenient route, not a new
one. It will not touch anyone who is not an Owner, and it leaves an audit entry.
"""
import logging

from app.database.session import get_session
from app.domain.security_policy import PasswordPolicy, validate_password
from app.domain.user import normalize_email
from app.models import Organization, Role, User, UserOrganization
from app.repositories.sql.audit_log_repository import record_audit_log
from app.security.passwords import hash_password

_logger = logging.getLogger(__name__)

OWNER_ROLE = "OWNER"
ACTION = "auth.owner_password_recovered"


class RecoveryError(Exception):
    """The reset was refused. The message is meant to be shown to the user."""


class WeakPasswordError(RecoveryError):
    """The chosen password breaks the organization's password policy; the
    caller can ask for another one."""


def reset_owner_password(email: str, new_password: str) -> None:
    email = normalize_email(email)
    with get_session() as db:
        user = db.query(User).filter_by(email=email).one_or_none()
        if user is None:
            raise RecoveryError(f"No account with the email {email!r} exists.")

        owner_membership = (
            db.query(UserOrganization)
            .join(Role, Role.id == UserOrganization.role_id)
            .filter(UserOrganization.user_id == user.id, Role.name == OWNER_ROLE)
            .first())
        if owner_membership is None and not user.is_superuser:
            raise RecoveryError(
                f"{email} is not an Owner. Ask an Owner to reset this password "
                "from the Users page.")
        if not user.is_active:
            raise RecoveryError(f"The account {email} is deactivated.")

        organization = (db.get(Organization, owner_membership.organization_id)
                        if owner_membership is not None else None)
        policy = (PasswordPolicy(
            min_length=organization.password_min_length,
            require_uppercase=organization.password_require_uppercase,
            require_number=organization.password_require_number,
            require_special_char=organization.password_require_special_char)
            if organization is not None else PasswordPolicy(
                min_length=8, require_uppercase=False, require_number=False,
                require_special_char=False))
        errors = validate_password(new_password, policy)
        if errors:
            raise WeakPasswordError("\n".join(errors))

        user.hashed_password = hash_password(new_password)
        user.must_change_password = False
        record_audit_log(
            db, organization_id=organization.id if organization else None,
            user_id=user.id, actor_email=email,
            organization_name=organization.name if organization else None,
            action=ACTION, entity_type="user", entity_id=user.id)
        _logger.warning("Owner password reset from the command line for %s", email)
