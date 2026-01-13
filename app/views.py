from datetime import timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Count

from .models import Product, Batch, Purchase, Sale, SaleItem, CashEntry
from .forms import (
    ProductForm, BatchForm,
    PurchaseForm, PurchaseItemFormSet,
    SaleForm, SaleItemFormSet,
    CashEntryForm
)
from .services import fifo_pick_batch, apply_purchase_to_stock, apply_sale_to_stock


# -------------------------
# DASHBOARD / INDEX
# -------------------------
def index(request):
    today = timezone.localdate()
    d45 = today + timedelta(days=45)
    d90 = today + timedelta(days=90)
    d180 = today + timedelta(days=180)

    # Sales basic stats (simple)
    today_sales_count = Sale.objects.filter(sale_date__date=today).count()
    today_qty_sold = SaleItem.objects.filter(sale__sale_date__date=today).aggregate(s=Sum("qty"))["s"] or 0

    # Cashbook today
    cash_in = CashEntry.objects.filter(created_at__date=today, entry_type="IN").aggregate(s=Sum("amount"))["s"] or 0
    cash_out = CashEntry.objects.filter(created_at__date=today, entry_type="OUT").aggregate(s=Sum("amount"))["s"] or 0

    # Expiry
    expired = Batch.objects.filter(expiry_date__lt=today, qty_available__gt=0).count()
    high = Batch.objects.filter(expiry_date__gte=today, expiry_date__lte=d45, qty_available__gt=0).count()
    med = Batch.objects.filter(expiry_date__gt=d45, expiry_date__lte=d90, qty_available__gt=0).count()
    low = Batch.objects.filter(expiry_date__gt=d90, expiry_date__lte=d180, qty_available__gt=0).count()

    # Low stock (simple Python check)
    products = Product.objects.filter(is_active=True).prefetch_related("batches")
    low_stock_list = []
    for p in products:
        total = sum(b.qty_available for b in p.batches.all())
        if p.reorder_level and total <= p.reorder_level:
            low_stock_list.append((p, total))
    low_stock_list = low_stock_list[:10]

    context = {
        "today": today,
        "today_sales_count": today_sales_count,
        "today_qty_sold": today_qty_sold,
        "cash_in": cash_in,
        "cash_out": cash_out,
        "cash_net": cash_in - cash_out,
        "expired": expired,
        "high": high,
        "med": med,
        "low": low,
        "low_stock_list": low_stock_list,
    }
    return render(request, "core/index.html", context)


# -------------------------
# PRODUCTS
# -------------------------
def product_list(request):
    q = request.GET.get("q", "").strip()
    qs = Product.objects.filter(is_active=True).select_related("generic", "company", "category").prefetch_related("batches")
    if q:
        qs = qs.filter(brand_name__icontains=q)

    items = []
    for p in qs.order_by("brand_name")[:300]:
        total = sum(b.qty_available for b in p.batches.all())
        items.append((p, total))
    return render(request, "core/products_list.html", {"items": items, "q": q})


def product_create(request):
    form = ProductForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Product added successfully.")
        return redirect("product_list")
    return render(request, "core/product_form.html", {"form": form, "title": "Add Product"})


def batch_list(request):
    q = request.GET.get("q", "").strip()
    qs = Batch.objects.select_related("product").all().order_by("expiry_date")
    if q:
        qs = qs.filter(product__brand_name__icontains=q)
    return render(request, "core/batches_list.html", {"batches": qs[:400], "q": q})


def batch_create(request):
    form = BatchForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Batch added successfully.")
        return redirect("batch_list")
    return render(request, "core/batch_form.html", {"form": form, "title": "Add Batch"})


# -------------------------
# PURCHASES
# -------------------------
def purchase_list(request):
    purchases = Purchase.objects.select_related("supplier").order_by("-purchase_date", "-id")[:200]
    return render(request, "core/purchase_list.html", {"purchases": purchases})


def purchase_create(request):
    purchase = Purchase()
    form = PurchaseForm(request.POST or None, instance=purchase)
    formset = PurchaseItemFormSet(request.POST or None, instance=purchase)

    if request.method == "POST" and form.is_valid() and formset.is_valid():
        purchase = form.save()
        formset.save()
        apply_purchase_to_stock(purchase)
        messages.success(request, "Purchase saved and stock updated.")
        return redirect("purchase_list")

    return render(request, "core/purchase_form.html", {"form": form, "formset": formset})


# -------------------------
# SALES / SIMPLE POS
# -------------------------
def sale_list(request):
    sales = Sale.objects.select_related("customer").order_by("-sale_date", "-id")[:200]
    return render(request, "core/sale_list.html", {"sales": sales})


def sale_create(request):
    sale = Sale()
    form = SaleForm(request.POST or None, instance=sale)
    formset = SaleItemFormSet(request.POST or None, instance=sale)

    if request.method == "POST" and form.is_valid() and formset.is_valid():
        sale = form.save()
        items = formset.save(commit=False)

        # FIFO AUTO-FILL: if product given but batch empty, pick FIFO batch
        for item in items:
            if item.product and not item.batch:
                b = fifo_pick_batch(item.product, item.qty)
                item.batch = b  # can be None if no stock; still allow sale (manual allowed)
                if not item.unit_price:
                    # set from batch or product default if missing
                    if b and b.sale_price is not None:
                        item.unit_price = b.sale_price
                    elif item.product.sale_price_default is not None:
                        item.unit_price = item.product.sale_price_default
            # tax auto from product if empty
            if item.product and (item.tax_percent is None or item.tax_percent == 0):
                item.tax_percent = item.product.tax_percent

            item.sale = sale
            item.save()

        # delete removed items
        for obj in formset.deleted_objects:
            obj.delete()

        apply_sale_to_stock(sale)
        messages.success(request, "Sale saved (FIFO applied if batch not selected).")
        return redirect("sale_list")

    return render(request, "core/sale_form.html", {"form": form, "formset": formset})


# -------------------------
# EXPIRY ALERTS
# -------------------------
def expiry_alerts(request):
    today = timezone.localdate()
    d45 = today + timedelta(days=45)
    d90 = today + timedelta(days=90)
    d180 = today + timedelta(days=180)

    context = {
        "expired": Batch.objects.filter(expiry_date__lt=today).select_related("product").order_by("expiry_date")[:200],
        "high": Batch.objects.filter(expiry_date__gte=today, expiry_date__lte=d45).select_related("product").order_by("expiry_date")[:200],
        "med": Batch.objects.filter(expiry_date__gt=d45, expiry_date__lte=d90).select_related("product").order_by("expiry_date")[:200],
        "low": Batch.objects.filter(expiry_date__gt=d90, expiry_date__lte=d180).select_related("product").order_by("expiry_date")[:200],
        "today": today,
    }
    return render(request, "core/expiry_alerts.html", context)


# -------------------------
# REPORTS (simple)
# -------------------------
def reports_daily(request):
    # choose date via query param ?date=YYYY-MM-DD
    date_str = request.GET.get("date")
    if date_str:
        day = timezone.datetime.fromisoformat(date_str).date()
    else:
        day = timezone.localdate()

    sales_count = Sale.objects.filter(sale_date__date=day).count()
    qty_sold = SaleItem.objects.filter(sale__sale_date__date=day).aggregate(s=Sum("qty"))["s"] or 0

    cash_in = CashEntry.objects.filter(created_at__date=day, entry_type="IN").aggregate(s=Sum("amount"))["s"] or 0
    cash_out = CashEntry.objects.filter(created_at__date=day, entry_type="OUT").aggregate(s=Sum("amount"))["s"] or 0

    return render(request, "core/report_daily.html", {
        "day": day,
        "sales_count": sales_count,
        "qty_sold": qty_sold,
        "cash_in": cash_in,
        "cash_out": cash_out,
        "cash_net": cash_in - cash_out
    })


def reports_monthly(request):
    # ?year=2026&month=1
    today = timezone.localdate()
    year = int(request.GET.get("year", today.year))
    month = int(request.GET.get("month", today.month))

    sales = Sale.objects.filter(sale_date__year=year, sale_date__month=month)
    sales_count = sales.count()
    qty_sold = SaleItem.objects.filter(sale__in=sales).aggregate(s=Sum("qty"))["s"] or 0

    # Most selling products (top 10 by qty)
    top = (
        SaleItem.objects.filter(sale__in=sales, product__isnull=False)
        .values("product__brand_name")
        .annotate(total_qty=Sum("qty"))
        .order_by("-total_qty")[:10]
    )

    return render(request, "core/report_monthly.html", {
        "year": year,
        "month": month,
        "sales_count": sales_count,
        "qty_sold": qty_sold,
        "top": top,
    })


# -------------------------
# CASHBOOK
# -------------------------
def cash_list(request):
    entries = CashEntry.objects.order_by("-created_at")[:300]
    return render(request, "core/cash_list.html", {"entries": entries})


def cash_create(request):
    form = CashEntryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Cash entry saved.")
        return redirect("cash_list")
    return render(request, "core/cash_form.html", {"form": form})
