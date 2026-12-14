"""SQLAlchemy-backed UnitRepository — mirrors category_repository.py."""
import uuid

from sqlalchemy.exc import IntegrityError

from app.core.exceptions import DuplicateUnitError, ResourceInUseError
from app.database.session import get_session
from app.models import Unit
from app.repositories.sql.constraint_utils import (
    constraint_name, is_foreign_key_violation, value_in_use)
from app.schemas.product import UnitCreate, UnitOut

_UNIQUE_CONSTRAINTS = {"ix_units_org_name", "ix_units_org_abbreviation"}


def _to_out(unit: Unit) -> UnitOut:
    return UnitOut(id=unit.id, name=unit.name, abbreviation=unit.abbreviation)


class SqlUnitRepository:
    def create(self, organization_id: uuid.UUID, data: UnitCreate) -> UnitOut:
        with get_session() as db:
            if (value_in_use(db, Unit, organization_id, data.name)
                    or value_in_use(db, Unit, organization_id, data.abbreviation,
                                    column="abbreviation")):
                raise DuplicateUnitError(data.name)
            unit = Unit(organization_id=organization_id, name=data.name,
                       abbreviation=data.abbreviation)
            db.add(unit)
            try:
                db.flush()
            except IntegrityError as exc:
                if constraint_name(exc) in _UNIQUE_CONSTRAINTS:
                    raise DuplicateUnitError(data.name) from exc
                raise
            return _to_out(unit)

    def update(self, organization_id: uuid.UUID, unit_id: uuid.UUID,
              data: UnitCreate) -> UnitOut | None:
        with get_session() as db:
            unit = db.get(Unit, unit_id)
            if unit is None or unit.organization_id != organization_id:
                return None
            if (value_in_use(db, Unit, organization_id, data.name, exclude_id=unit.id)
                    or value_in_use(db, Unit, organization_id, data.abbreviation,
                                    column="abbreviation", exclude_id=unit.id)):
                raise DuplicateUnitError(data.name)
            unit.name = data.name
            unit.abbreviation = data.abbreviation
            try:
                db.flush()
            except IntegrityError as exc:
                if constraint_name(exc) in _UNIQUE_CONSTRAINTS:
                    raise DuplicateUnitError(data.name) from exc
                raise
            return _to_out(unit)

    def delete(self, organization_id: uuid.UUID, unit_id: uuid.UUID) -> None:
        with get_session() as db:
            unit = db.get(Unit, unit_id)
            if unit is not None and unit.organization_id == organization_id:
                name = unit.name  # read now: the session is unusable after a failed flush
                db.delete(unit)
                try:
                    db.flush()
                except IntegrityError as exc:
                    if is_foreign_key_violation(exc):
                        raise ResourceInUseError("Unit", name) from exc
                    raise

    def list_all(self, organization_id: uuid.UUID) -> list[UnitOut]:
        with get_session() as db:
            rows = (db.query(Unit).filter_by(organization_id=organization_id)
                   .order_by(Unit.name).all())
            return [_to_out(u) for u in rows]

    def get_by_id(self, organization_id: uuid.UUID, unit_id: uuid.UUID) -> UnitOut | None:
        with get_session() as db:
            unit = db.get(Unit, unit_id)
            if unit is None or unit.organization_id != organization_id:
                return None
            return _to_out(unit)
