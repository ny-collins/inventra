"""URL routes for business expenses."""

from django.urls import path

from apps.expenses.views import (
    ExpenseCreateView,
    ExpenseDeleteView,
    ExpenseListView,
    ExpenseUpdateView,
)

app_name = "expenses"

urlpatterns = [
    path("", ExpenseListView.as_view(), name="list"),
    path("new/", ExpenseCreateView.as_view(), name="create"),
    path("<int:pk>/edit/", ExpenseUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", ExpenseDeleteView.as_view(), name="delete"),
]
