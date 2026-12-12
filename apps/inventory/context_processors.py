"""Template context processor exposing low-stock alerts and business currency."""

from apps.accounts.models import BusinessProfile
from apps.inventory.models import Product


def low_stock_alerts(request) -> dict:
    """Provide global low-stock alert count, preview list, and currency symbol."""
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return {
            "low_stock_count": 0,
            "low_stock_preview": [],
            "currency_symbol": "$",
            "business_name": "Inventra",
        }

    low_stock_qs = (
        Product.objects.filter(owner=request.user)
        .low_stock()
        .select_related("category")
        .order_by("stock_quantity", "name")
    )
    profile = BusinessProfile.objects.filter(user=request.user).first()
    return {
        "low_stock_count": low_stock_qs.count(),
        "low_stock_preview": list(low_stock_qs[:5]),
        "currency_symbol": profile.currency_symbol if profile else "$",
        "business_name": profile.business_name if profile else request.user.username,
    }
