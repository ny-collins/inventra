"""Inventory app configuration."""

from django.apps import AppConfig


class InventoryConfig(AppConfig):
    """AppConfig for inventory categories, products, and stock alerts."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.inventory"
