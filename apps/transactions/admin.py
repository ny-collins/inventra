"""Admin registration for transaction models."""

from django.contrib import admin

from apps.transactions.models import StockTransaction, TransactionItem


class TransactionItemInline(admin.TabularInline):
    model = TransactionItem
    extra = 0
    can_delete = False
    readonly_fields = ("product", "quantity", "unit_price", "unit_cost", "line_total")

    def has_add_permission(self, request, obj=None) -> bool:
        return False


@admin.register(StockTransaction)
class StockTransactionAdmin(admin.ModelAdmin):
    list_display = ("reference", "transaction_type", "owner", "total_amount", "occurred_at")
    list_filter = ("transaction_type", "occurred_at")
    search_fields = ("reference", "counterparty", "owner__username")
    readonly_fields = (
        "owner",
        "transaction_type",
        "reference",
        "counterparty",
        "total_amount",
        "notes",
        "occurred_at",
        "created_at",
    )
    inlines = [TransactionItemInline]

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
