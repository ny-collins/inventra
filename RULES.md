# Inventra — Engineering & Development Rules

These rules govern all code, architecture, security, and workflow decisions in the Inventra repository.

---

## 1. Architecture & Layering
1. **Modular Monolith**: All domain apps live under `apps/` (`accounts`, `inventory`, `transactions`, `expenses`, `dashboard`), with project configuration under `config/`.
2. **Thin Views, Service Layer**:
   - Django views handle HTTP concerns only (authentication, form binding, HTTP responses/redirects).
   - Business rules and multi-model writes live in `services.py` inside each app.
3. **Atomic Stock Mutations**:
   - Any operation that changes `Product.stock_quantity` (sales, purchases, adjustments) **must** execute inside `django.db.transaction.atomic()`.
   - Lock target product rows with `select_for_update()` where supported, validate sufficient stock before decrementing, and never allow `stock_quantity` to become negative.
4. **Strict Multi-Tenant (Owner) Isolation**:
   - Every business entity (`Category`, `Product`, `StockTransaction`, `Expense`) belongs to an `owner` (`settings.AUTH_USER_MODEL`).
   - All views and services must scope querysets strictly to `owner=request.user` (using `OwnerScopedMixin` / explicit owner filtering). Never expose another user's records by ID.

## 2. Data & Financial Integrity
1. **Decimal Only for Currency**: Always use `DecimalField(max_digits=12, decimal_places=2)` and Python `decimal.Decimal` for prices, costs, totals, and expenses. Never use `float`.
2. **Server-Side Calculations**: Never trust client-submitted totals or derived values. Always compute `line_total` and `total_amount` on the server from validated inputs.
3. **Consistent Timestamps & Timezones**: Keep `USE_TZ = True` and use `django.utils.timezone.now()` / `timezone.localdate()` rather than naive `datetime.now()`.

## 3. Security & Configuration
1. **Environment Variables**: Never hardcode `SECRET_KEY`, `DEBUG`, or `ALLOWED_HOSTS`. Load configuration from environment variables (`.env` locally via `python-dotenv`; never commit `.env`).
2. **Authentication & CSRF**:
   - Protect all application views with `@login_required` or `LoginRequiredMixin`.
   - Keep Django CSRF middleware enabled on all state-changing `POST` endpoints.
3. **Safe Defaults in Production**: Support `DEBUG=False`, explicit `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and static serving via WhiteNoise / PythonAnywhere static mapping.

## 4. Code Quality & Style
1. **Tooling**: Format and lint all Python code with **Ruff** (`line-length = 100`, target `py310+`).
2. **Simplicity & Reuse**:
   - Extract shared mixins/helpers (e.g., `OwnerScopedMixin`, shared CSV export/date-range helpers) instead of duplicating logic.
   - Keep functions focused, with shallow nesting and early returns.
   - Add concise docstrings to models, services, mixins, and forms; explain *why* in comments for non-obvious invariants.

## 5. Testing & Git Workflow
1. **Test Coverage for Business Rules**:
   - Every core invariant (owner isolation, sale decrementing stock, blocking overselling, purchase incrementing stock, low-stock threshold alerts, expense/report aggregation, CSV export) must have automated Django tests.
2. **Verification Gate**:
   - Run `ruff check .` and `python manage.py test` before every commit or deployment.
3. **Conventional Commits**:
   - Use clear prefixes: `feat:`, `fix:`, `chore:`, `docs:`, `test:`.
