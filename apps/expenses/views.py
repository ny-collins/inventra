"""Views for managing business expenses."""

from decimal import Decimal

from django.contrib import messages
from django.db.models import Sum
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from apps.common import OwnerScopedMixin, normalize_date_range, parse_iso_date
from apps.expenses.forms import ExpenseForm
from apps.expenses.models import Expense


class ExpenseListView(OwnerScopedMixin, ListView):
    """List expenses with category and date-range filtering."""

    model = Expense
    template_name = "expenses/expense_list.html"
    context_object_name = "expenses"
    paginate_by = 15

    def _parsed_date_range(self):
        raw_from = self.request.GET.get("date_from", "").strip()
        raw_to = self.request.GET.get("date_to", "").strip()
        return normalize_date_range(parse_iso_date(raw_from), parse_iso_date(raw_to))

    def get_queryset(self):
        qs = super().get_queryset()
        category = self.request.GET.get("category", "").strip().upper()
        date_from, date_to = self._parsed_date_range()

        if category in dict(Expense.ExpenseCategory.choices):
            qs = qs.filter(category=category)
        if date_from:
            qs = qs.filter(incurred_on__gte=date_from)
        if date_to:
            qs = qs.filter(incurred_on__lte=date_to)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        filtered_qs = self.get_queryset()
        total = filtered_qs.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        date_from, date_to = self._parsed_date_range()
        context["filtered_total"] = total
        context["categories"] = Expense.ExpenseCategory.choices
        context["selected_category"] = self.request.GET.get("category", "").strip().upper()
        context["date_from"] = date_from.isoformat() if date_from else ""
        context["date_to"] = date_to.isoformat() if date_to else ""
        return context


class ExpenseCreateView(OwnerScopedMixin, CreateView):
    """Create a new business expense."""

    model = Expense
    form_class = ExpenseForm
    template_name = "expenses/expense_form.html"
    success_url = reverse_lazy("expenses:list")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, f'Expense "{form.instance.title}" recorded.')
        return super().form_valid(form)


class ExpenseUpdateView(OwnerScopedMixin, UpdateView):
    """Edit an existing business expense."""

    model = Expense
    form_class = ExpenseForm
    template_name = "expenses/expense_form.html"
    success_url = reverse_lazy("expenses:list")

    def form_valid(self, form):
        messages.success(self.request, f'Expense "{form.instance.title}" updated.')
        return super().form_valid(form)


class ExpenseDeleteView(OwnerScopedMixin, DeleteView):
    """Delete an operating expense."""

    model = Expense
    template_name = "expenses/expense_confirm_delete.html"
    success_url = reverse_lazy("expenses:list")

    def form_valid(self, form):
        title = self.get_object().title
        response = super().form_valid(form)
        messages.success(self.request, f'Expense "{title}" deleted.')
        return response
