"""Views for listing, creating, and inspecting sales and purchases."""

import json

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.views import View
from django.views.generic import DetailView, ListView

from apps.common import OwnerScopedMixin
from apps.inventory.models import Product
from apps.transactions.forms import StockTransactionForm, TransactionItemFormSet
from apps.transactions.models import StockTransaction
from apps.transactions.services import (
    TransactionLineInput,
    TransactionValidationError,
    record_stock_transaction,
)


class TransactionListView(OwnerScopedMixin, ListView):
    """List sales and purchases with type and date-range filters."""

    model = StockTransaction
    template_name = "transactions/transaction_list.html"
    context_object_name = "transactions"
    paginate_by = 15

    def get_queryset(self):
        qs = super().get_queryset().prefetch_related("items__product")
        tx_type = self.request.GET.get("type", "").strip().upper()
        date_from = self.request.GET.get("date_from", "").strip()
        date_to = self.request.GET.get("date_to", "").strip()

        if tx_type in {
            StockTransaction.TransactionType.SALE,
            StockTransaction.TransactionType.PURCHASE,
        }:
            qs = qs.filter(transaction_type=tx_type)
        if date_from:
            qs = qs.filter(occurred_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(occurred_at__date__lte=date_to)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["selected_type"] = self.request.GET.get("type", "").strip().upper()
        context["date_from"] = self.request.GET.get("date_from", "").strip()
        context["date_to"] = self.request.GET.get("date_to", "").strip()
        return context


class TransactionCreateView(LoginRequiredMixin, View):
    """Record a multi-item sale or stock purchase transaction."""

    template_name = "transactions/transaction_form.html"

    def _build_product_catalog_json(self, user) -> str:
        products = Product.objects.filter(owner=user).active().order_by("name")
        payload = {
            str(p.id): {
                "selling_price": str(p.selling_price),
                "cost_price": str(p.cost_price),
                "stock": p.stock_quantity,
            }
            for p in products
        }
        return json.dumps(payload)

    def get(self, request):
        default_type = request.GET.get("type", StockTransaction.TransactionType.SALE).upper()
        if default_type not in {
            StockTransaction.TransactionType.SALE,
            StockTransaction.TransactionType.PURCHASE,
        }:
            default_type = StockTransaction.TransactionType.SALE

        header_form = StockTransactionForm(initial={"transaction_type": default_type})
        formset = TransactionItemFormSet(form_kwargs={"owner": request.user})
        return render(
            request,
            self.template_name,
            {
                "header_form": header_form,
                "formset": formset,
                "product_catalog_json": self._build_product_catalog_json(request.user),
            },
        )

    def post(self, request):
        header_form = StockTransactionForm(request.POST)
        formset = TransactionItemFormSet(request.POST, form_kwargs={"owner": request.user})

        if header_form.is_valid() and formset.is_valid():
            lines = [
                TransactionLineInput(
                    product_id=form.cleaned_data["product"].id,
                    quantity=form.cleaned_data["quantity"],
                    unit_price=form.cleaned_data.get("unit_price"),
                )
                for form in formset
                if form.cleaned_data and not form.cleaned_data.get("DELETE", False)
            ]

            if not lines:
                messages.error(request, "Please keep at least one line item.")
            else:
                try:
                    tx = record_stock_transaction(
                        owner=request.user,
                        transaction_type=header_form.cleaned_data["transaction_type"],
                        lines=lines,
                        counterparty=header_form.cleaned_data["counterparty"],
                        reference=header_form.cleaned_data["reference"],
                        notes=header_form.cleaned_data["notes"],
                        occurred_at=header_form.cleaned_data["occurred_at"],
                    )
                    messages.success(
                        request,
                        f"{tx.get_transaction_type_display()} ({tx.reference}) recorded.",
                    )
                    return redirect("transactions:detail", pk=tx.pk)
                except TransactionValidationError as exc:
                    messages.error(request, str(exc))

        return render(
            request,
            self.template_name,
            {
                "header_form": header_form,
                "formset": formset,
                "product_catalog_json": self._build_product_catalog_json(request.user),
            },
        )


class TransactionDetailView(OwnerScopedMixin, DetailView):
    """Display full receipt/detail view for a recorded transaction."""

    model = StockTransaction
    template_name = "transactions/transaction_detail.html"
    context_object_name = "transaction"

    def get_queryset(self):
        return super().get_queryset().prefetch_related("items__product")
