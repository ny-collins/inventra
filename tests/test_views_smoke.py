"""Smoke tests verifying all primary GET pages render without template or URL errors."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.expenses.models import Expense
from apps.inventory.models import Category, Product
from apps.transactions.models import StockTransaction
from apps.transactions.services import TransactionLineInput, record_stock_transaction

User = get_user_model()


class ViewsSmokeTests(TestCase):
    """Ensure every primary page renders cleanly with HTTP 200."""

    def setUp(self) -> None:
        self.user = User.objects.create_user(username="smoke_owner", password="Password123!")
        self.category = Category.objects.create(owner=self.user, name="General")
        self.product = Product.objects.create(
            owner=self.user,
            category=self.category,
            name="Sample Item",
            sku="SMP-01",
            cost_price=Decimal("4.00"),
            selling_price=Decimal("10.00"),
            stock_quantity=8,
            low_stock_threshold=5,
        )
        self.tx = record_stock_transaction(
            owner=self.user,
            transaction_type=StockTransaction.TransactionType.SALE,
            lines=[TransactionLineInput(product_id=self.product.id, quantity=1)],
        )
        self.expense = Expense.objects.create(
            owner=self.user,
            title="Packaging",
            amount=Decimal("12.00"),
        )

    def test_public_auth_pages_render(self) -> None:
        for name in ("accounts:login", "accounts:register"):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_authenticated_pages_render(self) -> None:
        self.client.force_login(self.user)
        urls = [
            reverse("dashboard:index"),
            reverse("dashboard:reports"),
            reverse("accounts:settings"),
            reverse("inventory:product_list"),
            reverse("inventory:product_create"),
            reverse("inventory:product_edit", args=[self.product.pk]),
            reverse("inventory:product_delete", args=[self.product.pk]),
            reverse("inventory:low_stock_list"),
            reverse("inventory:category_list"),
            reverse("inventory:category_delete", args=[self.category.pk]),
            reverse("transactions:list"),
            reverse("transactions:create"),
            reverse("transactions:detail", args=[self.tx.pk]),
            reverse("expenses:list"),
            reverse("expenses:create"),
            reverse("expenses:edit", args=[self.expense.pk]),
            reverse("expenses:delete", args=[self.expense.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
