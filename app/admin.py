# core/admin.py
from django.contrib import admin
from django.db.models import Sum
from django.utils import timezone
from datetime import timedelta

from .models import (
    Company, Generic, Category, Supplier, Customer,
    Product, Batch,
    Purchase, PurchaseItem,
    Sale, SaleItem,
    SaleReturn, SaleReturnItem,
    PurchaseReturn, PurchaseReturnItem,
    CashEntry
)


# ----------------------------
# BASIC MASTER TABLES
# ----------------------------

@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "phone")
    search_fields = ("name", "phone")
    ordering = ("name",)


@admin.register(Generic)
class GenericAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("name", "phone")
    search_fields = ("name", "phone", "address")
    ordering = ("name",)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("display_name", "phone")
    search_fields = ("name", "phone")
    ordering = ("name",)

    @admin.display(description="Customer")
    def display_name(self, obj):
        return obj.name or "Walk-in Customer"


# ----------------------------
# PRODUCT + BATCH (STOCK)
# ----------------------------

class BatchInline(admin.TabularInline):
    model = Batch
    extra = 0
    fields = ("batch_no", "expiry_date", "purchase_price", "sale_price", "qty_available")
    show_change_link = True


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "brand_name",
        "generic_name",
        "company_name",
        "category",
        "barcode",
        "tax_percent",
        "sale_price_default",
        "reorder_level",
        "total_stock_admin",
        "low_stock_admin",
        "near_expiry_admin",
        "is_active",
    )

    # ✅ company_name is CharField, can still be used in list_filter in many DBs,
    # but to keep it safe and simple we filter only category + is_active.
    list_filter = ("category", "is_active")

    # ✅ FIX: These are text fields now
    search_fields = ("brand_name", "barcode", "generic_name", "company_name")

    # ✅ FIX: autocomplete_fields only works for FK/M2M, so keep only category
    autocomplete_fields = ("category",)

    inlines = [BatchInline]
    ordering = ("brand_name",)

    fieldsets = (
        ("Main Info", {
            "fields": ("brand_name", "generic_name", "company_name", "category", "barcode", "is_active")
        }),
        ("Pricing & Tax", {
            "fields": ("sale_price_default", "tax_percent")
        }),
        ("Stock Rules", {
            "fields": ("reorder_level",)
        }),
    )

    @admin.display(description="Total Stock")
    def total_stock_admin(self, obj):
        total = obj.batches.aggregate(s=Sum("qty_available"))["s"] or 0
        return total

    @admin.display(description="Low Stock?", boolean=True)
    def low_stock_admin(self, obj):
        total = obj.batches.aggregate(s=Sum("qty_available"))["s"] or 0
        return obj.reorder_level > 0 and total <= obj.reorder_level

    @admin.display(description="Near Expiry?", boolean=True)
    def near_expiry_admin(self, obj):
        limit = timezone.now().date() + timedelta(days=45)
        return obj.batches.filter(expiry_date__lte=limit, qty_available__gt=0).exists()


@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = (
        "product",
        "batch_no",
        "expiry_date",
        "qty_available",
        "purchase_price",
        "sale_price",
        "expiry_status",
    )

    # ✅ FIX: product__company doesn't exist. Use product__company_name OR remove.
    list_filter = ("product__category", "product__company_name")

    search_fields = ("product__brand_name", "batch_no", "product__barcode", "product__company_name", "product__generic_name")
    autocomplete_fields = ("product",)
    date_hierarchy = "expiry_date"
    ordering = ("expiry_date", "product__brand_name")

    @admin.display(description="Expiry Status")
    def expiry_status(self, obj):
        today = timezone.now().date()
        if obj.expiry_date < today:
            return "🔴 Expired"
        if obj.expiry_date <= today + timedelta(days=45):
            return "🔴 High (≤45d)"
        if obj.expiry_date <= today + timedelta(days=90):
            return "🟡 Medium (≤3m)"
        if obj.expiry_date <= today + timedelta(days=180):
            return "🟢 Low (≤6m)"
        return "✅ OK"


# ----------------------------
# PURCHASE
# ----------------------------

class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 0
    autocomplete_fields = ("product", "batch")
    fields = (
        "product", "batch", "qty", "unit_price",
        "disc1_percent", "disc1_amount",
        "disc2_percent", "disc2_amount",
        "tax_percent",
    )


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ("id", "supplier", "invoice_no", "purchase_date", "items_count")
    list_filter = ("purchase_date", "supplier")
    search_fields = ("invoice_no", "supplier__name")
    autocomplete_fields = ("supplier",)
    date_hierarchy = "purchase_date"
    inlines = [PurchaseItemInline]
    ordering = ("-purchase_date", "-id")

    @admin.display(description="Items")
    def items_count(self, obj):
        return obj.items.count()


@admin.register(PurchaseItem)
class PurchaseItemAdmin(admin.ModelAdmin):
    list_display = ("purchase", "product", "batch", "qty", "unit_price", "tax_percent")
    list_filter = ("purchase__purchase_date", "product__category")
    search_fields = ("product__brand_name", "batch__batch_no", "purchase__invoice_no")
    autocomplete_fields = ("purchase", "product", "batch")
    date_hierarchy = "purchase__purchase_date"


# ----------------------------
# SALES / POS
# ----------------------------

class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0
    autocomplete_fields = ("product", "batch")
    fields = (
        "product", "manual_name", "batch", "qty",
        "unit_price", "tax_percent",
        "disc_percent", "disc_amount",
    )


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("id", "sale_date", "customer_display", "payment_type", "items_count")
    list_filter = ("payment_type", "sale_date")
    search_fields = ("id", "customer__name", "customer__phone")
    autocomplete_fields = ("customer",)
    date_hierarchy = "sale_date"
    inlines = [SaleItemInline]
    ordering = ("-sale_date", "-id")

    @admin.display(description="Customer")
    def customer_display(self, obj):
        if obj.customer:
            return obj.customer.name or "Walk-in Customer"
        return "Walk-in Customer"

    @admin.display(description="Items")
    def items_count(self, obj):
        return obj.items.count()


@admin.register(SaleItem)
class SaleItemAdmin(admin.ModelAdmin):
    list_display = ("sale", "item_name", "batch", "qty", "unit_price", "tax_percent")
    list_filter = ("sale__sale_date", "product__category")
    search_fields = ("product__brand_name", "manual_name", "batch__batch_no", "sale__id")
    autocomplete_fields = ("sale", "product", "batch")
    date_hierarchy = "sale__sale_date"

    @admin.display(description="Item")
    def item_name(self, obj):
        return obj.product.brand_name if obj.product else obj.manual_name


# ----------------------------
# RETURNS
# ----------------------------

class SaleReturnItemInline(admin.TabularInline):
    model = SaleReturnItem
    extra = 0
    autocomplete_fields = ("sale_item", "product", "batch")
    fields = ("sale_item", "product", "batch", "qty")


@admin.register(SaleReturn)
class SaleReturnAdmin(admin.ModelAdmin):
    list_display = ("id", "sale", "return_date", "reason", "items_count")
    list_filter = ("return_date",)
    search_fields = ("sale__id", "reason")
    autocomplete_fields = ("sale",)
    date_hierarchy = "return_date"
    inlines = [SaleReturnItemInline]
    ordering = ("-return_date", "-id")

    @admin.display(description="Items")
    def items_count(self, obj):
        return obj.items.count()


@admin.register(SaleReturnItem)
class SaleReturnItemAdmin(admin.ModelAdmin):
    list_display = ("sale_return", "sale_item", "product", "batch", "qty")
    autocomplete_fields = ("sale_return", "sale_item", "product", "batch")


class PurchaseReturnItemInline(admin.TabularInline):
    model = PurchaseReturnItem
    extra = 0
    autocomplete_fields = ("product", "batch")
    fields = ("product", "batch", "qty")


@admin.register(PurchaseReturn)
class PurchaseReturnAdmin(admin.ModelAdmin):
    list_display = ("id", "purchase", "return_date", "return_type", "reason", "items_count")
    list_filter = ("return_type", "return_date")
    search_fields = ("purchase__invoice_no", "reason", "purchase__supplier__name")
    autocomplete_fields = ("purchase",)
    date_hierarchy = "return_date"
    inlines = [PurchaseReturnItemInline]
    ordering = ("-return_date", "-id")

    @admin.display(description="Items")
    def items_count(self, obj):
        return obj.items.count()


@admin.register(PurchaseReturnItem)
class PurchaseReturnItemAdmin(admin.ModelAdmin):
    list_display = ("purchase_return", "product", "batch", "qty")
    autocomplete_fields = ("purchase_return", "product", "batch")


# ----------------------------
# CASHBOOK
# ----------------------------

@admin.register(CashEntry)
class CashEntryAdmin(admin.ModelAdmin):
    list_display = ("entry_type", "amount", "title", "created_at")
    list_filter = ("entry_type", "created_at")
    search_fields = ("title", "note")
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
