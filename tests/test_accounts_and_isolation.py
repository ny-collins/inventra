"""Tests for accounts, authentication, and multi-tenant owner isolation."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import BusinessProfile
from apps.expenses.models import Expense
from apps.inventory.models import Category, Product
from apps.transactions.models import StockTransaction
from apps.transactions.services import TransactionLineInput, record_stock_transaction

User = get_user_model()


class AccountsAndIsolationTests(TestCase):
    """Verify registration, auth guards, and strict per-owner isolation."""

    def setUp(self) -> None:
        self.owner_a = User.objects.create_user(username="shop_a", password="Password123!")
        self.owner_b = User.objects.create_user(username="shop_b", password="Password123!")
        self.category_a = Category.objects.create(owner=self.owner_a, name="Electronics")
        self.product_a = Product.objects.create(
            owner=self.owner_a,
            category=self.category_a,
            name="USB-C Cable",
            sku="ELEC-01",
            cost_price=Decimal("3.00"),
            selling_price=Decimal("9.00"),
            stock_quantity=10,
            low_stock_threshold=3,
        )
        self.tx_a = record_stock_transaction(
            owner=self.owner_a,
            transaction_type=StockTransaction.TransactionType.SALE,
            lines=[TransactionLineInput(product_id=self.product_a.id, quantity=1)],
        )
        self.expense_a = Expense.objects.create(
            owner=self.owner_a,
            title="Shop Wi-Fi",
            amount=Decimal("25.00"),
        )

    def test_unauthenticated_redirects_to_login(self) -> None:
        dashboard_url = reverse("dashboard:index")
        response = self.client.get(dashboard_url)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={dashboard_url}")

    def test_registration_creates_business_profile(self) -> None:
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "new_shop",
                "email": "new@shop.test",
                "business_name": "Sunrise Mart",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
            },
        )
        self.assertRedirects(response, reverse("dashboard:index"))
        user = User.objects.get(username="new_shop")
        profile = BusinessProfile.objects.get(user=user)
        self.assertEqual(profile.business_name, "Sunrise Mart")

    def test_owner_b_cannot_access_owner_a_records(self) -> None:
        self.client.force_login(self.owner_b)

        urls_404 = [
            reverse("inventory:product_edit", args=[self.product_a.pk]),
            reverse("inventory:product_delete", args=[self.product_a.pk]),
            reverse("inventory:category_delete", args=[self.category_a.pk]),
            reverse("transactions:detail", args=[self.tx_a.pk]),
            reverse("expenses:edit", args=[self.expense_a.pk]),
            reverse("expenses:delete", args=[self.expense_a.pk]),
        ]
        for url in urls_404:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)
