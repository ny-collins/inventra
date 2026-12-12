"""URL routes for landing page, dashboard, and reports."""

from django.urls import path

from apps.dashboard.views import DashboardView, LandingView, ReportsView

app_name = "dashboard"

urlpatterns = [
    path("", LandingView.as_view(), name="landing"),
    path("dashboard/", DashboardView.as_view(), name="index"),
    path("reports/", ReportsView.as_view(), name="reports"),
]
