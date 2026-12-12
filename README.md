# Inventra — Smart Inventory and Business Management System

Inventra is a web-based inventory, sales, purchase, and expense management application built for small and medium-sized businesses using **Python, Django, SQLite, HTML/CSS, and Bootstrap 5**.

## Features
- **Business Owner Accounts & Shop Settings**: Registration, login/logout, per-owner data isolation, configurable business name, currency symbol, and default low-stock threshold.
- **Product & Category Management**: Searchable catalog with SKU tracking, cost/selling pricing, stock levels, and automatic archival when products have historical transactions.
- **Low-Stock Notifications**: Navbar alert bell + dedicated watchlist for items at or below their reorder threshold.
- **Atomic Sales & Purchases**: Multi-line transaction recording (`SALE` and `PURCHASE`) inside atomic database transactions with oversell protection and printable receipts.
- **Business Expenses**: Categorized expense tracking (`Rent`, `Utilities`, `Salaries`, `Supplies`, `Transport`, `Marketing`, `Other`) with date-range totals.
- **Dashboard & Financial Reports**: Live KPIs, 14-day sales vs. expenses Chart.js visualization, top-selling products, date-filtered profit reports, and CSV export.

## Local Quickstart

```bash
# 1. Create virtual environment and install dependencies
uv sync

# 2. Copy local environment config
cp .env.example .env

# 3. Apply database migrations and seed demo data
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo

# 4. Run development server
.venv/bin/python manage.py runserver
```

Demo login (created by `seed_demo`):
- **Username:** `demo`
- **Password:** `InventraDemo123!`

## Running Quality Checks & Tests

```bash
.venv/bin/ruff check .
.venv/bin/python manage.py check
.venv/bin/python manage.py test -v 2
```

## Project Rules & Deployment
- Engineering & coding rules: [RULES.md](RULES.md)
- Free PythonAnywhere hosting guide: [DEPLOYMENT.md](DEPLOYMENT.md)
