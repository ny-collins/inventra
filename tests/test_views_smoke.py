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

    def test_landing_page_for_visitors_and_redirect_for_signed_in_users(self) -> None:
        anon_response = self.client.get(reverse("dashboard:landing"))
        self.assertEqual(anon_response.status_code, 200)
        self.assertContains(anon_response, "Run your shop with clarity")
        self.assertContains(anon_response, reverse("accounts:register"))
        self.assertContains(anon_response, reverse("accounts:login"))

        self.client.force_login(self.user)
        auth_response = self.client.get(reverse("dashboard:landing"))
        self.assertRedirects(auth_response, reverse("dashboard:index"))

    def test_public_auth_pages_render_with_password_toggle_and_favicon(self) -> None:
        for name in ("accounts:login", "accounts:register"):
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "password-toggle-btn")
                self.assertContains(response, 'aria-label="Show password"')
                self.assertContains(response, "inventra-logo.svg")

    def test_malformed_and_reversed_date_filters_do_not_crash(self) -> None:
        self.client.force_login(self.user)
        for name in ("transactions:list", "expenses:list", "dashboard:reports"):
            with self.subTest(name=name):
                bad = self.client.get(f"{reverse(name)}?date_from=not-a-date&date_to=2026-99-99")
                self.assertEqual(bad.status_code, 200)
                reversed_range = self.client.get(
                    f"{reverse(name)}?date_from=2026-12-31&date_to=2026-01-01"
                )
                self.assertEqual(reversed_range.status_code, 200)

    def test_product_list_pagination_preserves_query_filters(self) -> None:
        for idx in range(18):
            Product.objects.create(
                owner=self.user,
                category=self.category,
                name=f"Batch Item {idx:02d}",
                sku=f"BAT-{idx:02d}",
                cost_price=Decimal("2.00"),
                selling_price=Decimal("5.00"),
                stock_quantity=10,
                low_stock_threshold=2,
            )

        self.client.force_login(self.user)
        response = self.client.get(f"{reverse('inventory:product_list')}?q=Batch")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Page 1 of 2")
        self.assertContains(response, "q=Batch")
        self.assertContains(response, "page=2")

    def test_transaction_create_shows_empty_catalog_guidance(self) -> None:
        empty_user = User.objects.create_user(username="empty_shop", password="Password123!")
        self.client.force_login(empty_user)
        response = self.client.get(reverse("transactions:create"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Add a product before recording a sale or purchase")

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
