"""Tests for inventory management, SKU rules, archiving, and low-stock alerts."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.inventory.forms import ProductForm
from apps.inventory.models import Category, Product
from apps.transactions.models import StockTransaction
from apps.transactions.services import TransactionLineInput, record_stock_transaction

User = get_user_model()


class InventoryAndAlertTests(TestCase):
    """Verify product CRUD, SKU uniqueness per owner, archiving, and alerts."""

    def setUp(self) -> None:
        self.user = User.objects.create_user(username="retailer", password="Password123!")
        self.other = User.objects.create_user(username="other", password="Password123!")
        self.category = Category.objects.create(owner=self.user, name="Snacks")

    def test_sku_unique_per_owner_but_reusable_across_owners(self) -> None:
        Product.objects.create(
            owner=self.user,
            category=self.category,
            name="Granola Bar",
            sku="SNK-100",
            cost_price=Decimal("1.00"),
            selling_price=Decimal("2.50"),
            stock_quantity=15,
            low_stock_threshold=5,
        )

        duplicate_form = ProductForm(
            data={
                "name": "Other Bar",
                "sku": "snk-100",
                "cost_price": "1.00",
                "selling_price": "2.50",
                "stock_quantity": 10,
                "low_stock_threshold": 5,
                "is_active": True,
            },
            owner=self.user,
        )
        self.assertFalse(duplicate_form.is_valid())
        self.assertIn("sku", duplicate_form.errors)

        other_owner_form = ProductForm(
            data={
                "name": "Granola Bar",
                "sku": "SNK-100",
                "cost_price": "1.00",
                "selling_price": "2.50",
                "stock_quantity": 10,
                "low_stock_threshold": 5,
                "is_active": True,
            },
            owner=self.other,
        )
        self.assertTrue(other_owner_form.is_valid())

    def test_low_stock_queryset_and_context_processor(self) -> None:
        low_item = Product.objects.create(
            owner=self.user,
            name="Bottled Water",
            sku="DRK-1",
            cost_price=Decimal("0.40"),
            selling_price=Decimal("1.00"),
            stock_quantity=4,
            low_stock_threshold=5,
        )
        Product.objects.create(
            owner=self.user,
            name="Healthy Stock Item",
            sku="DRK-2",
            cost_price=Decimal("1.00"),
            selling_price=Decimal("2.00"),
            stock_quantity=20,
            low_stock_threshold=5,
        )

        self.assertEqual(list(Product.objects.filter(owner=self.user).low_stock()), [low_item])

        self.client.force_login(self.user)
        response = self.client.get(reverse("inventory:low_stock_list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["low_stock_count"], 1)
        self.assertContains(response, "Bottled Water")

    def test_deleting_product_with_transactions_archives_instead(self) -> None:
        product = Product.objects.create(
            owner=self.user,
            name="Notebook",
            sku="STN-1",
            cost_price=Decimal("2.00"),
            selling_price=Decimal("5.00"),
            stock_quantity=10,
            low_stock_threshold=2,
        )
        record_stock_transaction(
            owner=self.user,
            transaction_type=StockTransaction.TransactionType.SALE,
            lines=[TransactionLineInput(product_id=product.id, quantity=2)],
        )

        self.client.force_login(self.user)
        response = self.client.post(reverse("inventory:product_delete", args=[product.pk]))
        self.assertRedirects(response, reverse("inventory:product_list"))

        product.refresh_from_db()
        self.assertFalse(product.is_active)
