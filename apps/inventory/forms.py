"""Forms for managing product categories and inventory items."""

from django import forms
from django.core.exceptions import ValidationError

from apps.accounts.forms import BootstrapFormMixin
from apps.inventory.models import Category, Product


class CategoryForm(BootstrapFormMixin, forms.ModelForm):
    """Create or rename an inventory category scoped to the owner."""

    class Meta:
        model = Category
        fields = ("name",)

    def __init__(self, *args, owner=None, **kwargs) -> None:
        self.owner = owner
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
        self.fields["name"].widget.attrs["placeholder"] = "e.g., Beverages, Electronics"

    def clean_name(self) -> str:
        name = self.cleaned_data["name"].strip()
        if self.owner and (
            Category.objects.filter(owner=self.owner, name__iexact=name)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise ValidationError("You already have a category with this name.")
        return name


class ProductForm(BootstrapFormMixin, forms.ModelForm):
    """Create or update an inventory product."""

    class Meta:
        model = Product
        fields = (
            "name",
            "sku",
            "category",
            "cost_price",
            "selling_price",
            "stock_quantity",
            "low_stock_threshold",
            "description",
            "is_active",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, owner=None, **kwargs) -> None:
        self.owner = owner
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
        if owner is not None:
            self.fields["category"].queryset = Category.objects.filter(owner=owner)
            if not self.instance.pk and hasattr(owner, "business_profile"):
                self.initial.setdefault(
                    "low_stock_threshold",
                    owner.business_profile.default_low_stock_threshold,
                )

    def clean_sku(self) -> str:
        sku = self.cleaned_data.get("sku", "").strip().upper()
        if sku and self.owner:
            exists = (
                Product.objects.filter(owner=self.owner, sku=sku)
                .exclude(pk=self.instance.pk)
                .exists()
            )
            if exists:
                raise ValidationError("Another product already uses this SKU.")
        return sku

    def clean_category(self):
        category = self.cleaned_data.get("category")
        if category and self.owner and category.owner_id != self.owner.id:
            raise ValidationError("Invalid category selection.")
        return category
