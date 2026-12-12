"""Admin registration for inventory models."""

from django.contrib import admin

from apps.inventory.models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "created_at")
    search_fields = ("name", "owner__username")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "sku",
        "owner",
        "category",
        "stock_quantity",
        "low_stock_threshold",
        "selling_price",
        "is_active",
    )
    list_filter = ("is_active", "category")
    search_fields = ("name", "sku", "owner__username")

    def get_readonly_fields(self, request, obj=None):
        if obj is not None:
            return ("stock_quantity",)
        return ()
