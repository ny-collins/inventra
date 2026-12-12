"""Accounts app configuration."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """AppConfig for user accounts and business profiles."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"

    def ready(self) -> None:
        import apps.accounts.signals  # noqa: F401
