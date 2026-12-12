"""Expenses app configuration."""

from django.apps import AppConfig


class ExpensesConfig(AppConfig):
    """AppConfig for tracking business operating expenses."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.expenses"
