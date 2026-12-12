"""URL routes for inventory management."""

from django.urls import path

from apps.inventory.views import (
    CategoryDeleteView,
    CategoryListCreateView,
    LowStockListView,
    ProductCreateView,
    ProductDeleteView,
    ProductListView,
    ProductUpdateView,
)

app_name = "inventory"

urlpatterns = [
    path("products/", ProductListView.as_view(), name="product_list"),
    path("products/new/", ProductCreateView.as_view(), name="product_create"),
    path("products/<int:pk>/edit/", ProductUpdateView.as_view(), name="product_edit"),
    path("products/<int:pk>/delete/", ProductDeleteView.as_view(), name="product_delete"),
    path("alerts/", LowStockListView.as_view(), name="low_stock_list"),
    path("categories/", CategoryListCreateView.as_view(), name="category_list"),
    path("categories/<int:pk>/delete/", CategoryDeleteView.as_view(), name="category_delete"),
]
