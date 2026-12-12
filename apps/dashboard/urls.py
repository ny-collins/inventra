"""URL routes for dashboard and reports."""

from django.urls import path

from apps.dashboard.views import DashboardView, ReportsView

app_name = "dashboard"

urlpatterns = [
    path("", DashboardView.as_view(), name="index"),
    path("reports/", ReportsView.as_view(), name="reports"),
]
