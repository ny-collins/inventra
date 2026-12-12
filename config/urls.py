"""Root URL configuration for Inventra."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("inventory/", include("apps.inventory.urls")),
    path("transactions/", include("apps.transactions.urls")),
    path("expenses/", include("apps.expenses.urls")),
    path("", include("apps.dashboard.urls")),
]
