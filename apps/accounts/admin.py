"""Admin registration for accounts models."""

from django.contrib import admin

from apps.accounts.models import BusinessProfile


@admin.register(BusinessProfile)
class BusinessProfileAdmin(admin.ModelAdmin):
    list_display = ("business_name", "user", "currency_symbol", "default_low_stock_threshold")
    search_fields = ("business_name", "user__username")
