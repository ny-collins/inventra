"""Account and business profile models."""

from django.conf import settings
from django.db import models


class BusinessProfile(models.Model):
    """Stores shop-level preferences for each registered business owner."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="business_profile",
    )
    business_name = models.CharField(max_length=120, default="My Business")
    currency_symbol = models.CharField(max_length=8, default="$")
    default_low_stock_threshold = models.PositiveIntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.business_name} ({self.user.username})"
