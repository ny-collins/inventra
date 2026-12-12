"""Management command to seed realistic demo inventory, sales, purchases, and expenses."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import BusinessProfile
from apps.expenses.models import Expense
from apps.inventory.models import Category, Product
from apps.transactions.models import StockTransaction
from apps.transactions.services import TransactionLineInput, record_stock_transaction

User = get_user_model()


class Command(BaseCommand):
    """Populate a demo account with realistic sample data for presentation/testing."""

    help = "Seed a demo user with sample categories, products, transactions, and expenses."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="demo", help="Username for the demo account.")
        parser.add_argument(
            "--password",
            default="InventraDemo123!",
            help="Password for the demo account when newly created.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        username = options["username"]
        password = options["password"]

        user, created = User.objects.get_or_create(
            username=username,
            defaults={"email": f"{username}@inventra.local"},
        )
        if created:
            user.set_password(password)
            user.save()

        profile, _ = BusinessProfile.objects.get_or_create(user=user)
        profile.business_name = "Urban Goods Boutique"
        profile.currency_symbol = "$"
        profile.default_low_stock_threshold = 5
        profile.save()

        if Product.objects.filter(owner=user).exists():
            self.stdout.write(
                self.style.WARNING(
                    f'User "{username}" already has products; skipping duplicate seed.'
                )
            )
            return

        categories = {
            name: Category.objects.create(owner=user, name=name)
            for name in ["Apparel", "Accessories", "Beverages", "Home Essentials"]
        }

        products = [
            Product.objects.create(
                owner=user,
                category=categories["Apparel"],
                name="Classic Cotton T-Shirt",
                sku="APP-001",
                cost_price=Decimal("8.50"),
                selling_price=Decimal("19.99"),
                stock_quantity=28,
                low_stock_threshold=8,
            ),
            Product.objects.create(
                owner=user,
                category=categories["Apparel"],
                name="Denim Everyday Jacket",
                sku="APP-002",
                cost_price=Decimal("26.00"),
                selling_price=Decimal("58.00"),
                stock_quantity=6,  # Ends at 4 after sample sales (below threshold 5)
                low_stock_threshold=5,
            ),
            Product.objects.create(
                owner=user,
                category=categories["Accessories"],
                name="Canvas Tote Bag",
                sku="ACC-001",
                cost_price=Decimal("5.00"),
                selling_price=Decimal("14.50"),
                stock_quantity=22,
                low_stock_threshold=6,
            ),
            Product.objects.create(
                owner=user,
                category=categories["Beverages"],
                name="Artisan Cold Brew Bottle",
                sku="BEV-001",
                cost_price=Decimal("1.80"),
                selling_price=Decimal("4.50"),
                stock_quantity=12,  # Ends at 3 after sample sales (below threshold 10)
                low_stock_threshold=10,
            ),
            Product.objects.create(
                owner=user,
                category=categories["Home Essentials"],
                name="Soy Wax Scented Candle",
                sku="HOM-001",
                cost_price=Decimal("6.20"),
                selling_price=Decimal("16.00"),
                stock_quantity=15,
                low_stock_threshold=5,
            ),
        ]

        now = timezone.now()
        # Historical restock purchase
        record_stock_transaction(
            owner=user,
            transaction_type=StockTransaction.TransactionType.PURCHASE,
            lines=[
                TransactionLineInput(product_id=products[0].id, quantity=20),
                TransactionLineInput(product_id=products[2].id, quantity=15),
            ],
            counterparty="Metro Wholesale Supply",
            notes="Monthly restock order",
            occurred_at=now - timedelta(days=10),
        )

        # Spread sample sales across recent days for chart visualization
        sample_sales = [
            (9, [(0, 3), (2, 2)], "Walk-in Customer"),
            (7, [(1, 1), (4, 2)], "A. Kamau"),
            (5, [(0, 4), (3, 5)], "Online Order #104"),
            (3, [(2, 3), (4, 2)], "Walk-in Customer"),
            (1, [(0, 2), (1, 1), (3, 4)], "M. Ochieng"),
            (0, [(0, 2), (4, 1)], "Today Walk-in"),
        ]
        for days_ago, item_specs, customer in sample_sales:
            lines = [
                TransactionLineInput(product_id=products[idx].id, quantity=qty)
                for idx, qty in item_specs
            ]
            record_stock_transaction(
                owner=user,
                transaction_type=StockTransaction.TransactionType.SALE,
                lines=lines,
                counterparty=customer,
                occurred_at=now - timedelta(days=days_ago),
            )

        today = timezone.localdate()
        Expense.objects.bulk_create(
            [
                Expense(
                    owner=user,
                    category=Expense.ExpenseCategory.RENT,
                    title="Shop Monthly Rent",
                    amount=Decimal("220.00"),
                    incurred_on=today - timedelta(days=12),
                ),
                Expense(
                    owner=user,
                    category=Expense.ExpenseCategory.UTILITIES,
                    title="Electricity & Wi-Fi",
                    amount=Decimal("45.50"),
                    incurred_on=today - timedelta(days=6),
                ),
                Expense(
                    owner=user,
                    category=Expense.ExpenseCategory.SUPPLIES,
                    title="Packaging Bags & Labels",
                    amount=Decimal("24.00"),
                    incurred_on=today - timedelta(days=2),
                ),
            ]
        )

        self.stdout.write(
            self.style.SUCCESS(
                f'Demo data seeded for user "{username}" (password: "{password}").'
            )
        )
