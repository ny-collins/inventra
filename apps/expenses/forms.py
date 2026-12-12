"""Forms for creating and updating business expenses."""

from django import forms

from apps.accounts.forms import BootstrapFormMixin
from apps.expenses.models import Expense


class ExpenseForm(BootstrapFormMixin, forms.ModelForm):
    """Form for recording an operating expense."""

    class Meta:
        model = Expense
        fields = ("title", "category", "amount", "incurred_on", "notes")
        widgets = {
            "incurred_on": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
