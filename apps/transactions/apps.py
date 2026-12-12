"""Transactions app configuration."""

from django.apps import AppConfig


class TransactionsConfig(AppConfig):
    """AppConfig for sales and stock purchase transactions."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.transactions"
