"""Dashboard and reporting app configuration."""

from django.apps import AppConfig


class DashboardConfig(AppConfig):
    """AppConfig for KPIs, charts, and business reports."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.dashboard"
