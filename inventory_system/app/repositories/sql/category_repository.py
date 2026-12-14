"""SQLAlchemy-backed CategoryRepository — real implementation, no excel/
equivalent (categories are a new capability the legacy app never had).
"""
import uuid

from sqlalchemy.exc import IntegrityError

from app.core.exceptions import DuplicateCategoryNameError, ResourceInUseError
from app.database.session import get_session
from app.models import Category
from app.repositories.sql.constraint_utils import (
    constraint_name, is_foreign_key_violation, value_in_use)
from app.schemas.product import CategoryCreate, CategoryOut

_UNIQUE_NAME_CONSTRAINT = "ix_categories_org_name"


def _to_out(category: Category) -> CategoryOut:
    return CategoryOut(id=category.id, name=category.name, description=category.description)


class SqlCategoryRepository:
    def create(self, organization_id: uuid.UUID, data: CategoryCreate) -> CategoryOut:
        with get_session() as db:
            if value_in_use(db, Category, organization_id, data.name):
                raise DuplicateCategoryNameError(data.name)
            category = Category(organization_id=organization_id, name=data.name,
                               description=data.description)
            db.add(category)
            try:
                db.flush()
            except IntegrityError as exc:
                if constraint_name(exc) == _UNIQUE_NAME_CONSTRAINT:
                    raise DuplicateCategoryNameError(data.name) from exc
                raise
            return _to_out(category)

    def update(self, organization_id: uuid.UUID, category_id: uuid.UUID,
              data: CategoryCreate) -> CategoryOut | None:
        with get_session() as db:
            category = db.get(Category, category_id)
            if category is None or category.organization_id != organization_id:
                return None
            if value_in_use(db, Category, organization_id, data.name, exclude_id=category.id):
                raise DuplicateCategoryNameError(data.name)
            category.name = data.name
            category.description = data.description
            try:
                db.flush()
            except IntegrityError as exc:
                if constraint_name(exc) == _UNIQUE_NAME_CONSTRAINT:
                    raise DuplicateCategoryNameError(data.name) from exc
                raise
            return _to_out(category)

    def delete(self, organization_id: uuid.UUID, category_id: uuid.UUID) -> None:
        with get_session() as db:
            category = db.get(Category, category_id)
            if category is not None and category.organization_id == organization_id:
                name = category.name  # read now: the session is unusable after a failed flush
                db.delete(category)
                try:
                    db.flush()
                except IntegrityError as exc:
                    if is_foreign_key_violation(exc):
                        raise ResourceInUseError("Category", name) from exc
                    raise

    def list_all(self, organization_id: uuid.UUID) -> list[CategoryOut]:
        with get_session() as db:
            rows = (db.query(Category).filter_by(organization_id=organization_id)
                   .order_by(Category.name).all())
            return [_to_out(c) for c in rows]

    def get_by_id(self, organization_id: uuid.UUID,
                 category_id: uuid.UUID) -> CategoryOut | None:
        with get_session() as db:
            category = db.get(Category, category_id)
            if category is None or category.organization_id != organization_id:
                return None
            return _to_out(category)
