"""URL routes for sales and purchases."""

from django.urls import path

from apps.transactions.views import (
    TransactionCreateView,
    TransactionDetailView,
    TransactionListView,
)

app_name = "transactions"

urlpatterns = [
    path("", TransactionListView.as_view(), name="list"),
    path("new/", TransactionCreateView.as_view(), name="create"),
    path("<int:pk>/", TransactionDetailView.as_view(), name="detail"),
]
