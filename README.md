# Inventory Management

A Windows desktop application for inventory, purchasing, sales, customers and
invoicing, built with PySide6, SQLAlchemy and PostgreSQL. The application lives in
[`inventory_system/`](inventory_system/).

- Overview, layout and development setup: [`inventory_system/README.md`](inventory_system/README.md)
- Building, releasing, installing and troubleshooting: [`inventory_system/docs/deployment.md`](inventory_system/docs/deployment.md)
- Design and layering rules: [`inventory_system/docs/architecture.md`](inventory_system/docs/architecture.md)

```bash
cd inventory_system
pip install -r requirements-dev.txt
python -m pytest -q
```

CI is in `.github/workflows/windows-build.yml`: it runs the tests, builds the
executable and installer, and attaches the installer to a GitHub Release on a `v*` tag.

The earlier Tkinter/Excel version was removed. It remains in git history, before the
commit that deleted it.
