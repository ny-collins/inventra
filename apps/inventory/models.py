"""Inventory models: categories and products with stock alert thresholds."""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q


class Category(models.Model):
    """Product category owned by a single business user."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="categories",
    )
    name = models.CharField(max_length=80)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "name"],
                name="unique_category_per_owner",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class ProductQuerySet(models.QuerySet):
    """Reusable queryset helpers for inventory visibility and alerts."""

    def active(self) -> "ProductQuerySet":
        return self.filter(is_active=True)

    def low_stock(self) -> "ProductQuerySet":
        return self.active().filter(stock_quantity__lte=F("low_stock_threshold"))

    def out_of_stock(self) -> "ProductQuerySet":
        return self.active().filter(stock_quantity=0)


class Product(models.Model):
    """Inventory item managed by a business owner."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="products",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    name = models.CharField(max_length=140)
    sku = models.CharField(max_length=40, blank=True, help_text="Optional stock-keeping unit")
    cost_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    selling_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    stock_quantity = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=5)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProductQuerySet.as_manager()

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "sku"],
                condition=~Q(sku=""),
                name="unique_nonempty_sku_per_owner",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.stock_quantity} in stock)"

    @property
    def is_out_of_stock(self) -> bool:
        return self.stock_quantity == 0

    @property
    def is_low_stock(self) -> bool:
        return self.is_active and self.stock_quantity <= self.low_stock_threshold

    @property
    def stock_value(self) -> Decimal:
        """Total inventory valuation at cost price."""
        return (self.cost_price * self.stock_quantity).quantize(Decimal("0.01"))

    @property
    def retail_value(self) -> Decimal:
        """Total potential revenue at selling price."""
        return (self.selling_price * self.stock_quantity).quantize(Decimal("0.01"))

    @property
    def unit_margin(self) -> Decimal:
        return (self.selling_price - self.cost_price).quantize(Decimal("0.01"))
