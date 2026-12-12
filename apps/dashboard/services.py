"""Aggregation services for dashboard KPIs and financial/sales reports."""

from datetime import date, timedelta
from decimal import Decimal

from django.db.models import DecimalField, ExpressionWrapper, F, Sum
from django.db.models.functions import Coalesce, TruncDate
from django.utils import timezone

from apps.expenses.models import Expense
from apps.inventory.models import Product
from apps.transactions.models import StockTransaction, TransactionItem

ZERO = Decimal("0.00")


def get_dashboard_metrics(owner) -> dict:
    """Compute summary KPIs, 14-day sales chart data, and recent activity."""
    today = timezone.localdate()
    start_14d = today - timedelta(days=13)
    start_30d = today - timedelta(days=29)

    active_products = Product.objects.filter(owner=owner).active()
    inventory_totals = active_products.aggregate(
        total_units=Coalesce(Sum("stock_quantity"), 0),
        stock_cost_value=Coalesce(
            Sum(
                ExpressionWrapper(
                    F("stock_quantity") * F("cost_price"),
                    output_field=DecimalField(max_digits=14, decimal_places=2),
                )
            ),
            ZERO,
        ),
    )

    tx_qs = StockTransaction.objects.filter(owner=owner)
    daily_sales = tx_qs.filter(
        transaction_type=StockTransaction.TransactionType.SALE,
        occurred_at__date=today,
    ).aggregate(
        total=Coalesce(Sum("total_amount"), ZERO),
    )["total"]

    monthly_sales = tx_qs.filter(
        transaction_type=StockTransaction.TransactionType.SALE,
        occurred_at__date__gte=start_30d,
        occurred_at__date__lte=today,
    ).aggregate(total=Coalesce(Sum("total_amount"), ZERO))["total"]

    monthly_expenses = Expense.objects.filter(
        owner=owner,
        incurred_on__gte=start_30d,
        incurred_on__lte=today,
    ).aggregate(total=Coalesce(Sum("amount"), ZERO))["total"]

    # Build continuous 14-day series for Chart.js.
    sales_by_day_rows = (
        tx_qs.filter(
            transaction_type=StockTransaction.TransactionType.SALE,
            occurred_at__date__gte=start_14d,
            occurred_at__date__lte=today,
        )
        .annotate(day=TruncDate("occurred_at"))
        .values("day")
        .annotate(total=Coalesce(Sum("total_amount"), ZERO))
    )
    sales_by_day = {row["day"]: row["total"] for row in sales_by_day_rows}

    expenses_by_day_rows = (
        Expense.objects.filter(
            owner=owner,
            incurred_on__gte=start_14d,
            incurred_on__lte=today,
        )
        .values("incurred_on")
        .annotate(total=Coalesce(Sum("amount"), ZERO))
    )
    expenses_by_day = {row["incurred_on"]: row["total"] for row in expenses_by_day_rows}

    chart_labels: list[str] = []
    chart_sales: list[float] = []
    chart_expenses: list[float] = []
    for offset in range(14):
        day = start_14d + timedelta(days=offset)
        chart_labels.append(day.strftime("%b %d"))
        chart_sales.append(float(sales_by_day.get(day, ZERO)))
        chart_expenses.append(float(expenses_by_day.get(day, ZERO)))

    top_products = list(
        TransactionItem.objects.filter(
            transaction__owner=owner,
            transaction__transaction_type=StockTransaction.TransactionType.SALE,
            transaction__occurred_at__date__gte=start_30d,
            transaction__occurred_at__date__lte=today,
        )
        .values("product__name", "product__sku")
        .annotate(
            units_sold=Coalesce(Sum("quantity"), 0),
            revenue=Coalesce(Sum("line_total"), ZERO),
        )
        .order_by("-units_sold", "-revenue")[:5]
    )

    recent_transactions = list(tx_qs.prefetch_related("items__product")[:6])
    low_stock_items = list(
        active_products.low_stock()
        .select_related("category")
        .order_by("stock_quantity", "name")[:6]
    )

    return {
        "total_products": active_products.count(),
        "total_stock_units": inventory_totals["total_units"],
        "stock_cost_value": inventory_totals["stock_cost_value"],
        "daily_sales": daily_sales,
        "monthly_sales": monthly_sales,
        "monthly_expenses": monthly_expenses,
        "chart_labels": chart_labels,
        "chart_sales": chart_sales,
        "chart_expenses": chart_expenses,
        "top_products": top_products,
        "recent_transactions": recent_transactions,
        "low_stock_items": low_stock_items,
    }


def get_sales_report(owner, date_from: date, date_to: date) -> dict:
    """Compute sales, purchase, expense, and profit breakdowns for a date range."""
    tx_qs = StockTransaction.objects.filter(
        owner=owner,
        occurred_at__date__gte=date_from,
        occurred_at__date__lte=date_to,
    )
    sales_qs = tx_qs.filter(transaction_type=StockTransaction.TransactionType.SALE)
    purchases_qs = tx_qs.filter(transaction_type=StockTransaction.TransactionType.PURCHASE)
    expenses_qs = Expense.objects.filter(
        owner=owner,
        incurred_on__gte=date_from,
        incurred_on__lte=date_to,
    )

    sales_revenue = sales_qs.aggregate(total=Coalesce(Sum("total_amount"), ZERO))["total"]
    purchases_total = purchases_qs.aggregate(total=Coalesce(Sum("total_amount"), ZERO))["total"]
    expenses_total = expenses_qs.aggregate(total=Coalesce(Sum("amount"), ZERO))["total"]

    sale_items_qs = TransactionItem.objects.filter(transaction__in=sales_qs)
    units_sold = sale_items_qs.aggregate(total=Coalesce(Sum("quantity"), 0))["total"]

    gross_profit = sale_items_qs.aggregate(
        profit=Coalesce(
            Sum(
                ExpressionWrapper(
                    (F("unit_price") - F("unit_cost")) * F("quantity"),
                    output_field=DecimalField(max_digits=14, decimal_places=2),
                )
            ),
            ZERO,
        )
    )["profit"]
    net_profit = (gross_profit - expenses_total).quantize(Decimal("0.01"))

    product_breakdown = list(
        sale_items_qs.values("product__name", "product__sku")
        .annotate(
            units_sold=Coalesce(Sum("quantity"), 0),
            revenue=Coalesce(Sum("line_total"), ZERO),
            gross_profit=Coalesce(
                Sum(
                    ExpressionWrapper(
                        (F("unit_price") - F("unit_cost")) * F("quantity"),
                        output_field=DecimalField(max_digits=14, decimal_places=2),
                    )
                ),
                ZERO,
            ),
        )
        .order_by("-revenue", "product__name")
    )

    expense_breakdown = list(
        expenses_qs.values("category")
        .annotate(total=Coalesce(Sum("amount"), ZERO))
        .order_by("-total")
    )
    category_labels = dict(Expense.ExpenseCategory.choices)
    for row in expense_breakdown:
        row["category_label"] = category_labels.get(row["category"], row["category"])

    return {
        "date_from": date_from,
        "date_to": date_to,
        "sales_count": sales_qs.count(),
        "units_sold": units_sold,
        "sales_revenue": sales_revenue,
        "purchases_total": purchases_total,
        "expenses_total": expenses_total,
        "gross_profit": gross_profit,
        "net_profit": net_profit,
        "product_breakdown": product_breakdown,
        "expense_breakdown": expense_breakdown,
        "sales_transactions": list(sales_qs.prefetch_related("items__product")),
    }
