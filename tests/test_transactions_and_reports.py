"""Tests for atomic transactions, expenses, dashboard metrics, and CSV reports."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.dashboard.services import get_dashboard_metrics, get_sales_report
from apps.expenses.models import Expense
from apps.inventory.models import Product
from apps.transactions.models import StockTransaction
from apps.transactions.services import (
    InsufficientStockError,
    TransactionLineInput,
    record_stock_transaction,
)

User = get_user_model()


class TransactionsAndReportsTests(TestCase):
    """Verify atomic stock mutations, oversell protection, expenses, and reports."""

    def setUp(self) -> None:
        self.user = User.objects.create_user(username="merchant", password="Password123!")
        self.product = Product.objects.create(
            owner=self.user,
            name="Leather Wallet",
            sku="WLT-01",
            cost_price=Decimal("10.00"),
            selling_price=Decimal("25.00"),
            stock_quantity=10,
            low_stock_threshold=3,
        )

    def test_sale_decrements_stock_and_computes_server_total(self) -> None:
        tx = record_stock_transaction(
            owner=self.user,
            transaction_type=StockTransaction.TransactionType.SALE,
            lines=[TransactionLineInput(product_id=self.product.id, quantity=4)],
            counterparty="Walk-in",
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 6)
        self.assertEqual(tx.total_amount, Decimal("100.00"))

    def test_sale_blocks_overselling_even_across_duplicate_lines(self) -> None:
        with self.assertRaises(InsufficientStockError):
            record_stock_transaction(
                owner=self.user,
                transaction_type=StockTransaction.TransactionType.SALE,
                lines=[
                    TransactionLineInput(product_id=self.product.id, quantity=6),
                    TransactionLineInput(product_id=self.product.id, quantity=5),
                ],
            )
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 10)
        self.assertEqual(StockTransaction.objects.filter(owner=self.user).count(), 0)

    def test_purchase_increments_stock(self) -> None:
        tx = record_stock_transaction(
            owner=self.user,
            transaction_type=StockTransaction.TransactionType.PURCHASE,
            lines=[TransactionLineInput(product_id=self.product.id, quantity=5)],
            counterparty="Wholesaler",
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 15)
        self.assertEqual(tx.total_amount, Decimal("50.00"))

    def test_transaction_create_view_end_to_end(self) -> None:
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("transactions:create"),
            {
                "transaction_type": "SALE",
                "counterparty": "Jane Doe",
                "reference": "",
                "occurred_at": timezone.localtime(timezone.now()).strftime("%Y-%m-%dT%H:%M"),
                "notes": "Cash payment",
                "form-TOTAL_FORMS": "1",
                "form-INITIAL_FORMS": "0",
                "form-MIN_NUM_FORMS": "1",
                "form-MAX_NUM_FORMS": "1000",
                "form-0-product": str(self.product.pk),
                "form-0-quantity": "2",
                "form-0-unit_price": "25.00",
            },
        )
        tx = StockTransaction.objects.get(owner=self.user)
        self.assertRedirects(response, reverse("transactions:detail", args=[tx.pk]))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 8)
        self.assertEqual(tx.total_amount, Decimal("50.00"))

    def test_dashboard_report_and_csv_export(self) -> None:
        record_stock_transaction(
            owner=self.user,
            transaction_type=StockTransaction.TransactionType.SALE,
            lines=[TransactionLineInput(product_id=self.product.id, quantity=3)],
        )
        Expense.objects.create(
            owner=self.user,
            category=Expense.ExpenseCategory.RENT,
            title="Booth Rent",
            amount=Decimal("20.00"),
            incurred_on=timezone.localdate(),
        )

        metrics = get_dashboard_metrics(self.user)
        self.assertEqual(metrics["total_products"], 1)
        self.assertEqual(metrics["total_stock_units"], 7)
        self.assertEqual(metrics["daily_sales"], Decimal("75.00"))
        self.assertEqual(metrics["monthly_expenses"], Decimal("20.00"))

        today = timezone.localdate()
        report = get_sales_report(self.user, today, today)
        self.assertEqual(report["sales_revenue"], Decimal("75.00"))
        self.assertEqual(report["gross_profit"], Decimal("45.00"))
        self.assertEqual(report["net_profit"], Decimal("25.00"))

        self.client.force_login(self.user)
        csv_response = self.client.get(
            f"{reverse('dashboard:reports')}?date_from={today}&date_to={today}&export=csv"
        )
        self.assertEqual(csv_response.status_code, 200)
        self.assertEqual(csv_response["Content-Type"], "text/csv")
        self.assertIn("Leather Wallet", csv_response.content.decode())

    def test_csv_export_neutralizes_formula_prefixes(self) -> None:
        formula_product = Product.objects.create(
            owner=self.user,
            name="=CMD('calc')",
            sku="+SKU-1",
            cost_price=Decimal("1.00"),
            selling_price=Decimal("2.00"),
            stock_quantity=5,
            low_stock_threshold=1,
        )
        record_stock_transaction(
            owner=self.user,
            transaction_type=StockTransaction.TransactionType.SALE,
            lines=[TransactionLineInput(product_id=formula_product.id, quantity=1)],
        )
        today = timezone.localdate()
        self.client.force_login(self.user)
        csv_response = self.client.get(
            f"{reverse('dashboard:reports')}?date_from={today}&date_to={today}&export=csv"
        )
        body = csv_response.content.decode()
        self.assertIn("'=CMD('calc')", body)
        self.assertIn("'+SKU-1", body)
