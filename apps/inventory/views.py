"""Views for inventory products, categories, and low-stock notifications."""

from django.contrib import messages
from django.db.models import ProtectedError, Q
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from apps.common import OwnerScopedMixin
from apps.inventory.forms import CategoryForm, ProductForm
from apps.inventory.models import Category, Product


class ProductListView(OwnerScopedMixin, ListView):
    """Display, search, and filter products owned by the logged-in user."""

    model = Product
    template_name = "inventory/product_list.html"
    context_object_name = "products"
    paginate_by = 15

    def get_queryset(self):
        qs = super().get_queryset().select_related("category")
        query = self.request.GET.get("q", "").strip()
        category_id = self.request.GET.get("category", "").strip()
        status = self.request.GET.get("status", "active").strip()

        if query:
            qs = qs.filter(Q(name__icontains=query) | Q(sku__icontains=query))
        if category_id.isdigit():
            qs = qs.filter(category_id=int(category_id))

        if status == "low":
            qs = qs.low_stock()
        elif status == "out":
            qs = qs.out_of_stock()
        elif status == "archived":
            qs = qs.filter(is_active=False)
        elif status == "all":
            pass
        else:
            qs = qs.active()

        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.filter(owner=self.request.user)
        context["search_query"] = self.request.GET.get("q", "").strip()
        context["selected_category"] = self.request.GET.get("category", "").strip()
        context["selected_status"] = self.request.GET.get("status", "active").strip()
        return context


class ProductCreateView(OwnerScopedMixin, CreateView):
    """Add a new product to the owner's inventory."""

    model = Product
    form_class = ProductForm
    template_name = "inventory/product_form.html"
    success_url = reverse_lazy("inventory:product_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["owner"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, f'Product "{form.instance.name}" added to inventory.')
        return super().form_valid(form)


class ProductUpdateView(OwnerScopedMixin, UpdateView):
    """Update product details, pricing, stock threshold, or active state."""

    model = Product
    form_class = ProductForm
    template_name = "inventory/product_form.html"
    success_url = reverse_lazy("inventory:product_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["owner"] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, f'Product "{form.instance.name}" updated.')
        return super().form_valid(form)


class ProductDeleteView(OwnerScopedMixin, DeleteView):
    """Delete a product, or archive it when referenced by existing transactions."""

    model = Product
    template_name = "inventory/product_confirm_delete.html"
    success_url = reverse_lazy("inventory:product_list")

    def form_valid(self, form):
        product = self.get_object()
        try:
            product.delete()
            messages.success(self.request, f'Product "{product.name}" deleted.')
        except ProtectedError:
            # Preserve historical sales/purchase audit trail if transactions reference this item.
            product.is_active = False
            product.save(update_fields=["is_active", "updated_at"])
            messages.warning(
                self.request,
                f'"{product.name}" has transaction history and was archived instead of deleted.',
            )
        return redirect(self.success_url)


class LowStockListView(OwnerScopedMixin, ListView):
    """Show all active products at or below their low-stock threshold."""

    model = Product
    template_name = "inventory/low_stock_list.html"
    context_object_name = "products"

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .low_stock()
            .select_related("category")
            .order_by("stock_quantity", "name")
        )


class CategoryListCreateView(OwnerScopedMixin, CreateView):
    """List existing categories and create a new category on the same page."""

    model = Category
    form_class = CategoryForm
    template_name = "inventory/category_list.html"
    success_url = reverse_lazy("inventory:category_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["owner"] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.filter(owner=self.request.user).prefetch_related(
            "products"
        )
        return context

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, f'Category "{form.instance.name}" created.')
        return super().form_valid(form)


class CategoryDeleteView(OwnerScopedMixin, DeleteView):
    """Delete an owner's category (products become uncategorized)."""

    model = Category
    template_name = "inventory/category_confirm_delete.html"
    success_url = reverse_lazy("inventory:category_list")

    def form_valid(self, form):
        category_name = self.get_object().name
        response = super().form_valid(form)
        messages.success(self.request, f'Category "{category_name}" deleted.')
        return response
