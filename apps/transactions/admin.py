"""Admin registration for transaction models."""

from django.contrib import admin

from apps.transactions.models import StockTransaction, TransactionItem


class TransactionItemInline(admin.TabularInline):
    model = TransactionItem
    extra = 0


@admin.register(StockTransaction)
class StockTransactionAdmin(admin.ModelAdmin):
    list_display = ("reference", "transaction_type", "owner", "total_amount", "occurred_at")
    list_filter = ("transaction_type", "occurred_at")
    search_fields = ("reference", "counterparty", "owner__username")
    inlines = [TransactionItemInline]
