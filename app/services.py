from django.db import transaction
from django.utils import timezone
from .models import Batch

def fifo_pick_batch(product, qty_needed=1):
    """
    Pick earliest-expiry batch that has stock.
    """
    return Batch.objects.filter(
        product=product,
        qty_available__gt=0
    ).order_by("expiry_date", "id").first()


@transaction.atomic
def apply_purchase_to_stock(purchase):
    """
    Increase stock for each purchase item.
    If batch exists, add qty; else create/attach batch manually by user.
    """
    for item in purchase.items.select_related("batch").all():
        if item.batch:
            item.batch.qty_available += int(item.qty)
            item.batch.save(update_fields=["qty_available"])


@transaction.atomic
def apply_sale_to_stock(sale):
    """
    Decrease stock for each sale item if it has a batch.
    Manual items (no product/batch) don't affect stock.
    """
    for item in sale.items.select_related("batch").all():
        if item.batch:
            item.batch.qty_available -= int(item.qty)
            if item.batch.qty_available < 0:
                item.batch.qty_available = 0
            item.batch.save(update_fields=["qty_available"])
