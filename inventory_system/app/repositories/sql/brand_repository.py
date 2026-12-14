"""SQLAlchemy-backed BrandRepository — mirrors category_repository.py."""
import uuid

from sqlalchemy.exc import IntegrityError

from app.core.exceptions import DuplicateBrandNameError, ResourceInUseError
from app.database.session import get_session
from app.models import Brand
from app.repositories.sql.constraint_utils import (
    constraint_name, is_foreign_key_violation, value_in_use)
from app.schemas.product import BrandCreate, BrandOut

_UNIQUE_NAME_CONSTRAINT = "ix_brands_org_name"


def _to_out(brand: Brand) -> BrandOut:
    return BrandOut(id=brand.id, name=brand.name, description=brand.description)


class SqlBrandRepository:
    def create(self, organization_id: uuid.UUID, data: BrandCreate) -> BrandOut:
        with get_session() as db:
            if value_in_use(db, Brand, organization_id, data.name):
                raise DuplicateBrandNameError(data.name)
            brand = Brand(organization_id=organization_id, name=data.name,
                         description=data.description)
            db.add(brand)
            try:
                db.flush()
            except IntegrityError as exc:
                if constraint_name(exc) == _UNIQUE_NAME_CONSTRAINT:
                    raise DuplicateBrandNameError(data.name) from exc
                raise
            return _to_out(brand)

    def update(self, organization_id: uuid.UUID, brand_id: uuid.UUID,
              data: BrandCreate) -> BrandOut | None:
        with get_session() as db:
            brand = db.get(Brand, brand_id)
            if brand is None or brand.organization_id != organization_id:
                return None
            if value_in_use(db, Brand, organization_id, data.name, exclude_id=brand.id):
                raise DuplicateBrandNameError(data.name)
            brand.name = data.name
            brand.description = data.description
            try:
                db.flush()
            except IntegrityError as exc:
                if constraint_name(exc) == _UNIQUE_NAME_CONSTRAINT:
                    raise DuplicateBrandNameError(data.name) from exc
                raise
            return _to_out(brand)

    def delete(self, organization_id: uuid.UUID, brand_id: uuid.UUID) -> None:
        with get_session() as db:
            brand = db.get(Brand, brand_id)
            if brand is not None and brand.organization_id == organization_id:
                name = brand.name  # read now: the session is unusable after a failed flush
                db.delete(brand)
                try:
                    db.flush()
                except IntegrityError as exc:
                    if is_foreign_key_violation(exc):
                        raise ResourceInUseError("Brand", name) from exc
                    raise

    def list_all(self, organization_id: uuid.UUID) -> list[BrandOut]:
        with get_session() as db:
            rows = (db.query(Brand).filter_by(organization_id=organization_id)
                   .order_by(Brand.name).all())
            return [_to_out(b) for b in rows]

    def get_by_id(self, organization_id: uuid.UUID, brand_id: uuid.UUID) -> BrandOut | None:
        with get_session() as db:
            brand = db.get(Brand, brand_id)
            if brand is None or brand.organization_id != organization_id:
                return None
            return _to_out(brand)
