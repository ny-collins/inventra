"""Forms for creating sales and purchase transactions."""

from django import forms
from django.forms import formset_factory
from django.utils import timezone

from apps.accounts.forms import BootstrapFormMixin
from apps.inventory.models import Product
from apps.transactions.models import StockTransaction


class StockTransactionForm(BootstrapFormMixin, forms.ModelForm):
    """Header form for recording a sale or purchase."""

    class Meta:
        model = StockTransaction
        fields = ("transaction_type", "counterparty", "reference", "occurred_at", "notes")
        widgets = {
            "occurred_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
        if not self.initial.get("occurred_at"):
            self.initial["occurred_at"] = timezone.localtime(timezone.now()).strftime(
                "%Y-%m-%dT%H:%M"
            )
        self.fields["occurred_at"].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S"]
        self.fields["counterparty"].widget.attrs["placeholder"] = "Customer or supplier (optional)"
        self.fields["reference"].widget.attrs["placeholder"] = "Auto-generated if left blank"


class TransactionItemForm(BootstrapFormMixin, forms.Form):
    """Single line item form for selecting a product, quantity, and unit price."""

    product = forms.ModelChoiceField(queryset=Product.objects.none(), empty_label="Select product")
    quantity = forms.IntegerField(min_value=1, initial=1)
    unit_price = forms.DecimalField(
        min_value=0,
        max_digits=12,
        decimal_places=2,
        required=False,
        help_text="Defaults to product selling/cost price if blank.",
    )

    def __init__(self, *args, owner=None, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
        if owner is not None:
            self.fields["product"].queryset = (
                Product.objects.filter(owner=owner).active().order_by("name")
            )


TransactionItemFormSet = formset_factory(
    TransactionItemForm,
    extra=1,
    min_num=1,
    validate_min=True,
    can_delete=True,
)
