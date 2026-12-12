"""Admin registration for expenses."""

from django.contrib import admin

from apps.expenses.models import Expense


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "amount", "incurred_on", "owner")
    list_filter = ("category", "incurred_on")
    search_fields = ("title", "owner__username")
