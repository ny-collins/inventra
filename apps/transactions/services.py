"""Domain services for atomic sales and purchase stock mutations."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from uuid import uuid4

from django.db import transaction
from django.utils import timezone

from apps.inventory.models import Product
from apps.transactions.models import StockTransaction, TransactionItem


class TransactionValidationError(ValueError):
    """Raised when transaction line items or metadata are invalid."""


class InsufficientStockError(TransactionValidationError):
    """Raised when a sale requests more units than currently available."""


@dataclass(frozen=True)
class TransactionLineInput:
    """Validated input data for a single transaction line item."""

    product_id: int
    quantity: int
    unit_price: Decimal | None = None


def _generate_reference(transaction_type: str, occurred_at) -> str:
    prefix = "SAL" if transaction_type == StockTransaction.TransactionType.SALE else "PUR"
    date_part = timezone.localtime(occurred_at).strftime("%Y%m%d")
    suffix = uuid4().hex[:6].upper()
    return f"{prefix}-{date_part}-{suffix}"


@transaction.atomic
def record_stock_transaction(
    *,
    owner,
    transaction_type: str,
    lines: list[TransactionLineInput],
    counterparty: str = "",
    reference: str = "",
    notes: str = "",
    occurred_at=None,
) -> StockTransaction:
    """Create a sale or purchase transaction and atomically adjust inventory stock."""
    valid_types = {
        StockTransaction.TransactionType.SALE,
        StockTransaction.TransactionType.PURCHASE,
    }
    if transaction_type not in valid_types:
        raise TransactionValidationError("Invalid transaction type.")

    if not lines:
        raise TransactionValidationError("At least one product line is required.")

    occurred = occurred_at or timezone.now()
    requested_totals_by_product: dict[int, int] = defaultdict(int)
    for line in lines:
        if line.quantity <= 0:
            raise TransactionValidationError("Quantity must be greater than zero.")
        requested_totals_by_product[line.product_id] += line.quantity

    product_ids = list(requested_totals_by_product.keys())
    locked_products = {
        product.id: product
        for product in Product.objects.select_for_update().filter(
            owner=owner,
            id__in=product_ids,
        )
    }

    if len(locked_products) != len(product_ids):
        raise TransactionValidationError("One or more selected products were not found.")

    for product in locked_products.values():
        if not product.is_active:
            raise TransactionValidationError(f'Product "{product.name}" is archived.')

    is_sale = transaction_type == StockTransaction.TransactionType.SALE
    if is_sale:
        for product_id, total_qty in requested_totals_by_product.items():
            product = locked_products[product_id]
            if product.stock_quantity < total_qty:
                raise InsufficientStockError(
                    f'Insufficient stock for "{product.name}": '
                    f"requested {total_qty}, available {product.stock_quantity}."
                )

    tx = StockTransaction.objects.create(
        owner=owner,
        transaction_type=transaction_type,
        reference=reference.strip() or _generate_reference(transaction_type, occurred),
        counterparty=counterparty.strip(),
        notes=notes.strip(),
        occurred_at=occurred,
        total_amount=Decimal("0.00"),
    )

    grand_total = Decimal("0.00")
    item_objects: list[TransactionItem] = []

    for line in lines:
        product = locked_products[line.product_id]
        default_price = product.selling_price if is_sale else product.cost_price
        resolved_price = (
            line.unit_price if line.unit_price is not None else default_price
        ).quantize(Decimal("0.01"))
        if resolved_price < Decimal("0.00"):
            raise TransactionValidationError("Unit price cannot be negative.")

        line_total = (resolved_price * line.quantity).quantize(Decimal("0.01"))
        grand_total += line_total

        item_objects.append(
            TransactionItem(
                transaction=tx,
                product=product,
                quantity=line.quantity,
                unit_price=resolved_price,
                line_total=line_total,
            )
        )

    TransactionItem.objects.bulk_create(item_objects)

    for product_id, total_qty in requested_totals_by_product.items():
        product = locked_products[product_id]
        if is_sale:
            product.stock_quantity -= total_qty
        else:
            product.stock_quantity += total_qty
        product.save(update_fields=["stock_quantity", "updated_at"])

    tx.total_amount = grand_total.quantize(Decimal("0.01"))
    tx.save(update_fields=["total_amount"])
    return tx
