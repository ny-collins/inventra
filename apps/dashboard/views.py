"""Dashboard and sales reporting views."""

import csv
from datetime import date, timedelta

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views import View

from apps.dashboard.services import get_dashboard_metrics, get_sales_report


def _parse_date(raw: str, fallback: date) -> date:
    if not raw:
        return fallback
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return fallback


class DashboardView(LoginRequiredMixin, View):
    """Main business overview with KPIs, sales trend chart, and low-stock alerts."""

    template_name = "dashboard/index.html"

    def get(self, request):
        metrics = get_dashboard_metrics(request.user)
        return render(request, self.template_name, metrics)


def _csv_safe(value) -> str:
    """Neutralize spreadsheet formula prefixes (=, +, -, @) in exported CSV cells."""
    text = str(value)
    if text and text[0] in {"=", "+", "-", "@"}:
        return f"'{text}"
    return text


class ReportsView(LoginRequiredMixin, View):
    """Date-filtered sales, profit, and expense report with CSV export."""

    template_name = "dashboard/reports.html"

    def get(self, request):
        today = timezone.localdate()
        default_from = today - timedelta(days=29)
        date_from = _parse_date(request.GET.get("date_from", "").strip(), default_from)
        date_to = _parse_date(request.GET.get("date_to", "").strip(), today)
        if date_from > date_to:
            date_from, date_to = date_to, date_from

        report = get_sales_report(request.user, date_from, date_to)

        if request.GET.get("export") == "csv":
            return self._export_csv(report)

        return render(request, self.template_name, report)

    def _export_csv(self, report: dict) -> HttpResponse:
        filename = f"inventra_sales_report_{report['date_from']}_to_{report['date_to']}.csv"
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'

        writer = csv.writer(response)
        writer.writerow(["Product", "SKU", "Units Sold", "Revenue", "Estimated Gross Profit"])
        for row in report["product_breakdown"]:
            writer.writerow(
                [
                    _csv_safe(row["product__name"]),
                    _csv_safe(row["product__sku"] or "-"),
                    row["units_sold"],
                    row["revenue"],
                    row["gross_profit"],
                ]
            )
        writer.writerow([])
        writer.writerow(["Summary Metric", "Amount"])
        writer.writerow(["Sales Revenue", report["sales_revenue"]])
        writer.writerow(["Purchases / Restocking", report["purchases_total"]])
        writer.writerow(["Operating Expenses", report["expenses_total"]])
        writer.writerow(["Estimated Gross Profit", report["gross_profit"]])
        writer.writerow(["Estimated Net Profit", report["net_profit"]])
        return response
