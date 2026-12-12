"""Business expense models."""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Expense(models.Model):
    """Operating expense incurred by a business owner."""

    class ExpenseCategory(models.TextChoices):
        RENT = "RENT", "Rent & Lease"
        UTILITIES = "UTILITIES", "Utilities & Internet"
        SALARIES = "SALARIES", "Salaries & Wages"
        SUPPLIES = "SUPPLIES", "Shop Supplies"
        TRANSPORT = "TRANSPORT", "Transport & Delivery"
        MARKETING = "MARKETING", "Marketing & Advertising"
        OTHER = "OTHER", "Other"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="expenses",
    )
    category = models.CharField(
        max_length=20,
        choices=ExpenseCategory.choices,
        default=ExpenseCategory.OTHER,
    )
    title = models.CharField(max_length=140)
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    incurred_on = models.DateField(default=timezone.localdate)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-incurred_on", "-id"]

    def __str__(self) -> str:
        return f"{self.title} ({self.amount})"
