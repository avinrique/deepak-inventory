"""app.main._connect_and_check_schema when the database is reachable but empty.

A setup that was cancelled or failed after the wizard saved the connection
leaves a configured, empty database. The packaged app must send the user back
to the wizard, not tell them to run alembic.
"""
import pytest

from app import main
from app.core.exceptions import SchemaVersionMismatchError


def test_empty_database_reopens_setup_then_succeeds(monkeypatch):
    results = [SchemaVersionMismatchError("head", None), None]

    def fake_check():
        outcome = results.pop(0)
        if outcome is not None:
            raise outcome

    wizard_calls = []
    monkeypatch.setattr("app.database.schema_check.check_schema_version", fake_check)
    monkeypatch.setattr(main, "_run_setup_wizard",
                        lambda allow_cancel: wizard_calls.append(allow_cancel) or True)

    assert main._connect_and_check_schema() is True
    assert wizard_calls == [True]


def test_empty_database_and_cancelled_setup_quits(monkeypatch):
    def fake_check():
        raise SchemaVersionMismatchError("head", None)

    monkeypatch.setattr("app.database.schema_check.check_schema_version", fake_check)
    monkeypatch.setattr(main, "_run_setup_wizard", lambda allow_cancel: False)

    assert main._connect_and_check_schema() is False
