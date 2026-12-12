"""Transaction models for sales and inventory purchases."""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.inventory.models import Product


class StockTransaction(models.Model):
    """Header record for a sale or stock restock purchase."""

    class TransactionType(models.TextChoices):
        SALE = "SALE", "Sale"
        PURCHASE = "PURCHASE", "Purchase / Restock"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="stock_transactions",
    )
    transaction_type = models.CharField(max_length=12, choices=TransactionType.choices)
    reference = models.CharField(max_length=40, blank=True)
    counterparty = models.CharField(
        max_length=120,
        blank=True,
        help_text="Customer name for sales or supplier name for purchases.",
    )
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    notes = models.TextField(blank=True)
    occurred_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-occurred_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "reference"],
                condition=~Q(reference=""),
                name="unique_nonempty_reference_per_owner",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.get_transaction_type_display()} {self.reference or self.pk}"


class TransactionItem(models.Model):
    """Line item belonging to a StockTransaction."""

    transaction = models.ForeignKey(
        StockTransaction,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="transaction_items",
    )
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    unit_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Snapshot of product unit cost when the transaction was recorded.",
    )
    line_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    def __str__(self) -> str:
        return f"{self.product.name} x {self.quantity}"
