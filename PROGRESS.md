# Progress Track Record

Inventory / billing system for Deepak. Snapshot taken **2026-12-14** from the
git history (66 commits, 2026-06-12 → 2026-10-09), the code, and a fresh test run.

## At a glance

| | |
|---|---|
| **Legacy app** (`inventory_app.py`, `storage.py`) | Tkinter + Excel. Retired, still runnable. 69 tests pass. |
| **Rewrite** (`inventory_system/`) | PySide6 + SQLAlchemy + PostgreSQL. Shipping. ~48k lines of Python incl. tests. |
| **Latest release tag** | `v1.1.0` (`app/__version__.py` now matches) |
| **Last commit** | 2026-10-09 |
| **Tests (rewrite)** | 824 passed, 267 skipped (DB integration tests skip without `INVENTORY_TEST_DATABASE_URL`) |
| **Migrations** | 19 Alembic revisions |
| **CI** | `tests.yml`, `windows-build.yml`, `release.yml` |

## Stack and architecture

`PySide6 UI → Services → Domain (Decimal) → Repositories → SQLAlchemy → PostgreSQL`

UI never touches the DB or holds business logic; permissions are enforced in the
service layer (`@require_permission`). Details: `inventory_system/docs/architecture.md`.

## Timeline

| Date | Milestone |
|---|---|
| 2026-06-12 | First commit: legacy Excel/Tkinter app |
| 2026-08-14 | Rewrite core: inventory, purchasing, sales, reporting service, invoice PDF preview/print, async UI loading, backup service, session timeout |
| 2026-08-15 | Users and auth: username/phone, user management and roles, self-service profile, account lockout, permission hints; customers (payments, returns, overpayment); duplicate-name guards; dashboard/theme polish |
| 2026-08-16 – 08-18 | CI: tests, Windows exe build, publish on tag (`v1.0.0`) |
| 2026-08-20 | Unified `TransactionItemsTable`, sales-order/return dialogs, independent stock-dialog loading, org-ID cascade restriction migration, input styling |
| 2026-08-21 | Order custom fields and delivery details, excise % on orders/invoices |
| 2026-08-23 | Tests: transaction totals, permissions, products, inventory |
| 2026-08-27 | Windows packaging (PR #2): DPAPI config fix, CI failure annotations, packaged self-test, logging/crash/UI-responsiveness tests |
| 2026-09-01 | Legacy-app hardening merged (PR #1) |
| 2026-10-09 | Bundled local PostgreSQL (PR #3): local server management, config tests, pinned to PG 17, `pg_ctl` lookup fixed for PyInstaller 6, subprocess output captured to file, superuser password set over a connection; `v1.1.0` |

## Feature status

### Done
- **Auth and security**: Argon2id passwords, 8-role permission catalog, idle session timeout, failed-login lockout, audit log, self-service profile
- **User management**: create/edit, active flag, role change, username/phone
- **Catalog**: products, categories, brands, units, with duplicate-name checks; product suggest popup
- **Inventory**: warehouses, stock in, stock adjustment, ledger-based stock
- **Purchasing**: suppliers, purchase orders, purchases page
- **Sales**: New Bill page, sales orders, returns, invoices, excise %, custom fields and delivery details
- **Customers**: management, payments, overpayment handling, returns
- **Invoices**: ReportLab PDF, preview dialog, printing
- **Reports and dashboard**: dashboard charts, reports page, CSV/Excel/PDF export
- **Backup**: `pg_dump`/`pg_restore` wrapper and service
- **Settings**, setup wizard, per-user config with DPAPI-encrypted DB password
- **Deployment**: PyInstaller onedir, Inno Setup installer (~90 MB), bundled PostgreSQL 17 (no server or internet needed), CI self-test and DPI screenshots, release on tag
- **Money correctness**: `Decimal` with `ROUND_HALF_UP` throughout (legacy used floats)

### Test coverage (rewrite)
66 test files across `services`, `repositories`, `models`, `ui`, `security`, `reports`,
`backup`, `database`, `config`, `core`, `workers`, `packaging`, `integration`.
Largest: sales repository and service, auth and user services, local server.

## Open items / next steps

- [x] **Version mismatch**: `VERSION` bumped to `1.1.0` to match the tag.
- [x] **Database tests**: run against a scratch PostgreSQL on 2026-12-14: 1086 passed, 2 failed, 5 skipped. The 2 failures (`tests/models/test_database_resilience.py`, schema-version tests) import `_PROJECT_ROOT`, which no longer exists in `app/database/schema_check.py`. Stale tests, still to fix.
- [x] **Invoice rounding bug**: invoice totals and return credits are now rounded to 2dp half-up (`app.domain.pricing.money`); regression tests added.
- [ ] Lower priority: login timing difference for unknown emails; lockout state is in-memory only; `app/domain/billing.py` is unused.
- [ ] **Retire the legacy app**: it is "still what real users run" per the root `README.md`, while `architecture.md` says the migration is finished. Reconcile the two and decide on a removal date.
- [ ] **Data migration**: no importer from legacy `sales.xlsx` / `purchases.xlsx` / `stock.xlsx` / `party.xlsx` into PostgreSQL was found. Confirm one is needed.
- [x] **Docs drift**: `architecture.md` Security row updated; its 19-migration count was already correct.
- [x] **Repo hygiene**: checked. `.env`, `__pycache__/`, `.pytest_cache/` and `.venv/` are not tracked by git. (`.env` holds only a placeholder URL comment; still keep real credentials out of it.)
- [ ] Windows-only items (installer, DPAPI, DPI scaling) are verified only through CI; do a manual install on a clean Windows 10/11 machine.

## How to update this file

After each work session, add a row to **Timeline**, move items between **Done** and
**Open items**, and refresh the **At a glance** numbers:

```bash
cd inventory_system && .venv/bin/python -m pytest -q   # rewrite suite
cd .. && python -m pytest -q                            # legacy suite
git log --format='%h %ad %s' --date=short | head
```
