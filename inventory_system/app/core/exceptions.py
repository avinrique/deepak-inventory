"""App-wide exception types, as opposed to bugs — Services raise these for
conditions the UI is expected to catch and show to the user."""
from decimal import Decimal


class AppError(Exception):
    """Base class for expected application-level errors."""


class DatabaseError(AppError):
    """Base for "we could not talk to the database" conditions.

    These are deliberately distinct from SchemaVersionMismatchError. The old
    code lumped them together — app.database.schema_check caught
    OperationalError while probing for the alembic_version table, so an
    unreachable host, a wrong password and a blocked port all surfaced to the
    user as "Database schema out of date. Run: alembic upgrade head", advice
    that is both useless and alarming. Each cause now carries its own
    message and its own remedy.

    ``detail`` is the underlying driver text: logged and available in a
    dialog's Details pane, never the headline shown to a user.
    """

    def __init__(self, message: str, detail: str = ""):
        self.detail = detail
        super().__init__(message)


class DatabaseUnavailableError(DatabaseError):
    """No route to the server: host unknown, connection refused, port
    blocked, or the machine is offline."""


class DatabaseAuthenticationError(DatabaseError):
    """The server answered and rejected the credentials, or refused access
    to that database. Distinct from Unavailable because the remedy is
    "check the username/password", not "check the network"."""


class DatabaseTimeoutError(DatabaseError):
    """The server accepted the TCP connection but did not complete the
    handshake in time — a suspended cloud instance, or a saturated link."""


class ResourceMissingError(AppError):
    """A file that must be inside the application bundle is not there —
    a stylesheet, alembic.ini, the migrations tree. Always a packaging
    defect (something missing from the PyInstaller spec's datas), never
    anything the user did, so the message says so.
    """

    def __init__(self, path: object):
        self.path = path
        super().__init__(
            f"A required application file is missing: {path}\n\n"
            "This installation is incomplete. Reinstalling should fix it.")


class SchemaVersionMismatchError(AppError):
    """Raised at startup when the database's alembic_version doesn't match
    the migration the running code expects. This has already caused a real
    production incident: a deployed database was one migration behind the
    code (missing invoices.overall_discount_amount), and the first user
    action that touched the new column crashed with a raw
    sqlalchemy.exc.ProgrammingError deep inside a repository call instead
    of failing clearly at startup. See app.database.schema_check.
    """
    def __init__(self, expected: str, actual: str | None):
        self.expected = expected
        self.actual = actual
        if actual is None:
            super().__init__(
                f"Database schema has no migrations applied (expected {expected!r}). "
                "Run: alembic upgrade head")
        else:
            super().__init__(
                f"Database schema is at revision {actual!r} but the running code expects "
                f"{expected!r}. Run: alembic upgrade head")


class DuplicateBillError(AppError):
    def __init__(self, bill_no: str):
        self.bill_no = bill_no
        super().__init__(f"Bill No {bill_no!r} already exists")


class InvalidCredentialsError(AppError):
    """Deliberately generic — never reveals whether the email exists, the
    account is deactivated, or the password was wrong."""

    def __init__(self):
        super().__init__("Invalid email or password")


class AccountLockedError(AppError):
    """Raised by AuthService.login instead of InvalidCredentialsError once
    too many failed attempts have been made for an email in a short window
    — see AuthService's module docstring for the lockout policy. Distinct
    from InvalidCredentialsError so the UI can tell someone who already
    knows they've been guessing wrong how long to wait, without that
    message ever appearing for a first wrong guess (which stays a generic
    "invalid credentials", revealing nothing about account existence).
    """
    def __init__(self, retry_after_seconds: int):
        self.retry_after_seconds = retry_after_seconds
        minutes = max(1, round(retry_after_seconds / 60))
        super().__init__(
            f"Too many failed login attempts. Try again in {minutes} minute"
            f"{'s' if minutes != 1 else ''}.")


class AmbiguousOrganizationError(AppError):
    """The user belongs to more than one organization and none is marked
    as their default — the caller must specify organization_id.

    ``organizations`` (organization_id, organization_name) pairs — is
    populated by AuthService.login so a UI caller (LoginWindow) can render
    a picker directly from the exception instead of needing a second,
    separately-authenticated lookup call it has no session to make yet.
    """

    def __init__(self, organizations: list[tuple] | None = None):
        self.organizations = organizations or []
        super().__init__(
            "This account belongs to multiple organizations — specify which one to log into")


class ProductValidationError(AppError):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


class DuplicateSkuError(AppError):
    def __init__(self, sku: str):
        self.sku = sku
        super().__init__(f"SKU {sku!r} already exists")


class DuplicateBarcodeError(AppError):
    def __init__(self, barcode: str):
        self.barcode = barcode
        super().__init__(f"Barcode {barcode!r} already exists")


class ProductNotFoundError(AppError):
    def __init__(self, product_id):
        self.product_id = product_id
        super().__init__(f"Product {product_id!r} not found")


class WarehouseNotFoundError(AppError):
    def __init__(self, warehouse_id):
        self.warehouse_id = warehouse_id
        super().__init__(f"Warehouse {warehouse_id!r} not found")


class UnitNotFoundError(AppError):
    def __init__(self, unit_id):
        self.unit_id = unit_id
        super().__init__(f"Unit {unit_id!r} not found")


class DuplicateWarehouseCodeError(AppError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(f"Warehouse code {code!r} already exists")


class ResourceInUseError(AppError):
    """Deleting something that other records still point at. Raised instead of
    letting the database's foreign-key error reach the user."""
    def __init__(self, kind: str, name: str):
        self.kind = kind
        self.name = name
        super().__init__(
            f"The {kind.lower()} {name!r} is still used by products, so it cannot be "
            f"deleted. Move those products to another {kind.lower()} first.")


class DuplicateCategoryNameError(AppError):
    def __init__(self, name: str):
        self.name = name
        super().__init__(f"Category {name!r} already exists")


class DuplicateBrandNameError(AppError):
    def __init__(self, name: str):
        self.name = name
        super().__init__(f"Brand {name!r} already exists")


class DuplicateUnitError(AppError):
    """Raised for either a duplicate unit name or a duplicate abbreviation
    — both are separately unique-constrained (ix_units_org_name/
    ix_units_org_abbreviation), but the message stays generic rather than
    parsing the DB driver's constraint-name text out of the error, which
    is fragile across Postgres/psycopg versions.
    """
    def __init__(self, name: str):
        self.name = name
        super().__init__(f"Unit {name!r} already exists (name or abbreviation in use)")


class InventoryValidationError(AppError):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


class InsufficientStockError(AppError):
    """Raised when an operation would take quantity_on_hand (or
    quantity_reserved) below zero and the organization does not allow
    negative stock (Organization.allow_negative_stock).
    """

    def __init__(self, product_id, warehouse_id, available: Decimal, requested: Decimal):
        self.product_id = product_id
        self.warehouse_id = warehouse_id
        self.available = available
        self.requested = requested
        super().__init__(
            f"Insufficient stock for product {product_id!r} at warehouse "
            f"{warehouse_id!r}: available {available}, requested {requested}")


class InvalidTransferError(AppError):
    def __init__(self, message: str):
        super().__init__(message)


class LowStockBlockedError(AppError):
    """Raised when Organization.low_stock_behavior is BLOCK_SALE and a sale
    would take a product's on-hand quantity below its
    Product.minimum_stock_level — distinct from InsufficientStockError:
    there is physically enough stock to fulfill the sale, the organization
    has simply chosen to protect its reorder buffer.
    """

    def __init__(self, product_id, warehouse_id, resulting_quantity: Decimal,
                minimum_stock_level: Decimal):
        self.product_id = product_id
        self.warehouse_id = warehouse_id
        self.resulting_quantity = resulting_quantity
        self.minimum_stock_level = minimum_stock_level
        super().__init__(
            f"Fulfilling this would leave product {product_id!r} at warehouse "
            f"{warehouse_id!r} at {resulting_quantity}, below its minimum stock level of "
            f"{minimum_stock_level}.")


class SupplierNotFoundError(AppError):
    def __init__(self, supplier_id):
        self.supplier_id = supplier_id
        super().__init__(f"Supplier {supplier_id!r} not found")


class PurchaseOrderNotFoundError(AppError):
    def __init__(self, purchase_order_id):
        self.purchase_order_id = purchase_order_id
        super().__init__(f"Purchase order {purchase_order_id!r} not found")


class PurchaseOrderItemNotFoundError(AppError):
    def __init__(self, purchase_order_item_id):
        self.purchase_order_item_id = purchase_order_item_id
        super().__init__(f"Purchase order item {purchase_order_item_id!r} not found")


class PurchaseOrderValidationError(AppError):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


class InvalidPurchaseOrderTransitionError(AppError):
    def __init__(self, current, target):
        self.current = current
        self.target = target
        super().__init__(f"Cannot move purchase order from {current!r} to {target!r}")


class CustomerNotFoundError(AppError):
    def __init__(self, customer_id):
        self.customer_id = customer_id
        super().__init__(f"Customer {customer_id!r} not found")


class DuplicateCustomerCodeError(AppError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(f"Customer code {code!r} already exists")


class CreditLimitExceededError(AppError):
    """Raised when a new sales order would push a customer's outstanding
    balance past their credit_limit — see SalesService.create_sales_order.
    Not raised at all for a customer with credit_limit=None (no limit
    enforced).
    """
    def __init__(self, available_credit, order_total):
        self.available_credit = available_credit
        self.order_total = order_total
        super().__init__(
            f"This order ({order_total}) exceeds the customer's available "
            f"credit ({available_credit}).")


class SalesOrderNotFoundError(AppError):
    def __init__(self, sales_order_id):
        self.sales_order_id = sales_order_id
        super().__init__(f"Sales order {sales_order_id!r} not found")


class SalesOrderItemNotFoundError(AppError):
    def __init__(self, sales_order_item_id):
        self.sales_order_item_id = sales_order_item_id
        super().__init__(f"Sales order item {sales_order_item_id!r} not found")


class SalesOrderValidationError(AppError):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


class InvalidSalesOrderTransitionError(AppError):
    def __init__(self, current, target):
        self.current = current
        self.target = target
        super().__init__(f"Cannot move sales order from {current!r} to {target!r}")


class InvoiceNotFoundError(AppError):
    def __init__(self, invoice_id):
        self.invoice_id = invoice_id
        super().__init__(f"Invoice {invoice_id!r} not found")


class DuplicateInvoiceError(AppError):
    def __init__(self, sales_order_id):
        self.sales_order_id = sales_order_id
        super().__init__(f"Sales order {sales_order_id!r} already has an invoice")


class DuplicateReferenceNumberError(AppError):
    def __init__(self, reference_number: str):
        self.reference_number = reference_number
        super().__init__(f"Reference number {reference_number!r} already exists")


class OverpaymentError(AppError):
    """Raised when a payment would exceed an invoice's outstanding balance
    — SalesOrderRepository.record_payment locks the Invoice row and checks
    this before inserting the Payment row, so two concurrent payments
    against the same invoice can't jointly overpay it either (see that
    method's docstring).
    """
    def __init__(self, amount: Decimal, outstanding_balance: Decimal):
        self.amount = amount
        self.outstanding_balance = outstanding_balance
        super().__init__(
            f"Payment of {amount} exceeds the outstanding balance of {outstanding_balance}")


class OrganizationNotFoundError(AppError):
    def __init__(self, organization_id):
        self.organization_id = organization_id
        super().__init__(f"Organization {organization_id!r} not found")


class OrganizationValidationError(AppError):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


class MembershipNotFoundError(AppError):
    def __init__(self, user_id, organization_id):
        self.user_id = user_id
        self.organization_id = organization_id
        super().__init__(f"User {user_id!r} has no membership in organization "
                         f"{organization_id!r}")


class BackupNotFoundError(AppError):
    def __init__(self, backup_id):
        self.backup_id = backup_id
        super().__init__(f"Backup {backup_id!r} not found")


class BackupFailedError(AppError):
    """error_message is already sanitized by app.backup.postgres_backup —
    safe to display to the user as-is."""
    def __init__(self, error_message: str | None):
        self.error_message = error_message
        super().__init__(error_message or "Backup failed.")


class BackupNotVerifiedError(AppError):
    def __init__(self, backup_id):
        self.backup_id = backup_id
        super().__init__(f"Backup {backup_id!r} has not passed verification — refusing to "
                         "restore from it. Re-run verification or choose another backup.")


class BackupRestoreFailedError(AppError):
    """error_message is already sanitized by app.backup.postgres_backup —
    safe to display to the user as-is."""
    def __init__(self, error_message: str | None):
        self.error_message = error_message
        super().__init__(error_message or "Restore failed.")


class PasswordPolicyViolationError(AppError):
    """Raised by UserService.create_user/AuthService.change_password when a
    user-supplied password doesn't meet the organization's configured
    password policy (see app.domain.security_policy)."""
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


class UserNotFoundError(AppError):
    def __init__(self, user_id):
        self.user_id = user_id
        super().__init__(f"User {user_id!r} not found")


class DuplicateEmailError(AppError):
    def __init__(self, email: str):
        self.email = email
        super().__init__(f"Email {email!r} already exists")


class DuplicateUsernameError(AppError):
    def __init__(self, username: str):
        self.username = username
        super().__init__(f"Username {username!r} already exists")


class OwnerProtectedError(AppError):
    """Raised when an operation would deactivate or demote an
    organization's Owner — see app.security.permissions's module docstring:
    "an Owner can't be removed/demoted, there's exactly one per
    organization" is an invariant enforced here, not just documented.
    """
    def __init__(self, user_id):
        self.user_id = user_id
        super().__init__(f"User {user_id!r} is this organization's Owner and cannot be "
                         "deactivated or demoted")


class UserValidationError(AppError):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


class RoleNotFoundError(AppError):
    def __init__(self, role_id):
        self.role_id = role_id
        super().__init__(f"Role {role_id!r} not found")


class SelfDeactivationError(AppError):
    """Raised when a user tries to deactivate their own account. Not a
    security boundary (an admin harming only themselves isn't a privilege
    issue) — an operational one: this is a desktop app with no separate
    super-admin console, so a lone admin who deactivates themselves (a
    misclick in a user list, most realistically) can lock their whole
    organization out with no recovery path short of direct DB access.
    """
    def __init__(self, user_id):
        self.user_id = user_id
        super().__init__("You cannot deactivate your own account")


class OwnerRoleNotAssignableError(AppError):
    """Raised when change_user_role is asked to assign the OWNER role —
    same one-Owner-per-organization invariant as OwnerProtectedError, from
    the other direction: nothing may be *promoted* to Owner through the
    generic role-change action either, only demoted/deactivated away from
    it. There is exactly one Owner per organization, set at organization
    creation; this endpoint isn't how ownership transfers.
    """
    def __init__(self, target_user_id):
        self.target_user_id = target_user_id
        super().__init__(f"User {target_user_id!r} cannot be assigned the OWNER role "
                         "through this action")
