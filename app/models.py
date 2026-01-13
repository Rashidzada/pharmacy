from django.db import models
from django.utils import timezone
from django.db.models import Sum
from decimal import Decimal


# ----------------------------
# MASTER / LOOKUP TABLES
# ----------------------------

class Company(models.Model):
    name = models.CharField(max_length=200, unique=True)
    phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Generic(models.Model):
    name = models.CharField(max_length=200, unique=True)

    def __str__(self):
        return self.name


class Category(models.Model):
    # Tablet, Syrup, Injection, etc.
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Supplier(models.Model):
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Customer(models.Model):
    # Walk-in supported: name/phone can be blank
    name = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=30, blank=True)

    def __str__(self):
        return self.name or "Walk-in Customer"


# ----------------------------
# PRODUCT + BATCH (Multi-batch)
# ----------------------------

class Product(models.Model):
    brand_name = models.CharField(max_length=200)                 # Panadol
    generic = models.ForeignKey(Generic, on_delete=models.SET_NULL, null=True, blank=True)
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)

    barcode = models.CharField(max_length=100, blank=True, db_index=True)

    tax_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)   # 0 means no tax
    sale_price_default = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    # if sale_price_default is empty => allow manual price in sale (client requirement)

    reorder_level = models.PositiveIntegerField(default=0)  # for low stock alert

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.brand_name

    @property
    def total_stock(self):
        # total stock from all batches
        total = self.batches.aggregate(s=Sum("qty_available"))["s"]
        return total or 0


class Batch(models.Model):
    """
    Each product can have multiple batches with different expiry, purchase price, etc.
    FIFO selling is: choose earliest expiry batch with qty_available > 0
    """
    product = models.ForeignKey(Product, related_name="batches", on_delete=models.CASCADE)
    batch_no = models.CharField(max_length=100, db_index=True)
    expiry_date = models.DateField(db_index=True)

    purchase_price = models.DecimalField(max_digits=12, decimal_places=2)
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)  # optional

    qty_available = models.IntegerField(default=0)  # simple offline stock number

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("product", "batch_no", "expiry_date")
        ordering = ["expiry_date", "id"]

    def __str__(self):
        return f"{self.product.brand_name} | Batch {self.batch_no} | Exp {self.expiry_date}"


# ----------------------------
# PURCHASES
# ----------------------------

class Purchase(models.Model):
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True)
    invoice_no = models.CharField(max_length=100, blank=True)
    purchase_date = models.DateField(default=timezone.now)

    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Purchase #{self.id} - {self.supplier or 'No Supplier'}"


class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    batch = models.ForeignKey(Batch, on_delete=models.SET_NULL, null=True, blank=True)

    qty = models.PositiveIntegerField()

    unit_price = models.DecimalField(max_digits=12, decimal_places=2)  # purchase price

    # Up to 2 discounts: percent OR amount (simple)
    disc1_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    disc1_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    disc2_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    disc2_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    tax_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)  # per item

    def line_subtotal(self):
        return Decimal(self.qty) * self.unit_price

    def __str__(self):
        return f"{self.product} x {self.qty}"


# ----------------------------
# SALES / POS
# ----------------------------

from decimal import Decimal
class Sale(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)

    sale_date = models.DateTimeField(default=timezone.now)

    # Bill-level discount
    bill_disc_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    bill_disc_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Payment type (simple)
    PAYMENT_CHOICES = [
        ("CASH", "Cash"),
        ("CARD", "Card"),
        ("CREDIT", "Credit"),
        ("MIX", "Mixed"),
    ]
    payment_type = models.CharField(max_length=10, choices=PAYMENT_CHOICES, default="CASH")

    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Sale #{self.id}"

    @property
    def total_items(self):
        return self.items.count()
    
    def subtotal(self):
        total = Decimal("0.00")
        for it in self.items.all():
            total += it.line_total()
        return total

    def bill_discount_value(self):
        """
        Bill-level discount:
        - If amount given, use it
        - Else if percent given, calculate from subtotal
        """
        sub = self.subtotal()
        if self.bill_disc_amount and self.bill_disc_amount > 0:
            return self.bill_disc_amount
        if self.bill_disc_percent and self.bill_disc_percent > 0:
            return (sub * self.bill_disc_percent / Decimal("100.0"))
        return Decimal("0.00")

    def grand_total(self):
        sub = self.subtotal()
        disc = self.bill_discount_value()
        total = sub - disc
        if total < 0:
            total = Decimal("0.00")
        return total
    


from decimal import Decimal
class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, related_name="items", on_delete=models.CASCADE)

    # product can be null for "manual sale" (not in inventory)
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    manual_name = models.CharField(max_length=200, blank=True)  # for manual item entry

    # batch optional: if product is from inventory, use batch (FIFO)
    batch = models.ForeignKey(Batch, on_delete=models.SET_NULL, null=True, blank=True)

    qty = models.PositiveIntegerField(default=1)

    unit_price = models.DecimalField(max_digits=12, decimal_places=2)  # can be manual
    tax_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)  # apply only if >0

    # item-level discount
    disc_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    disc_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    def __str__(self):
        name = self.product.brand_name if self.product else self.manual_name
        return f"{name} x {self.qty}"
    


    def line_subtotal(self):
        return Decimal(self.qty) * self.unit_price

    def item_discount_value(self):
        """
        Item-level discount:
        - If amount given, use it
        - Else if percent given, apply on line_subtotal
        """
        sub = self.line_subtotal()
        if self.disc_amount and self.disc_amount > 0:
            return self.disc_amount
        if self.disc_percent and self.disc_percent > 0:
            return (sub * self.disc_percent / Decimal("100.0"))
        return Decimal("0.00")

    def line_total(self):
        return self.line_subtotal() - self.item_discount_value()



# ----------------------------
# RETURNS (simple but complete)
# ----------------------------

class SaleReturn(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.SET_NULL, null=True, blank=True)
    return_date = models.DateTimeField(default=timezone.now)
    reason = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"SaleReturn #{self.id}"


class SaleReturnItem(models.Model):
    sale_return = models.ForeignKey(SaleReturn, related_name="items", on_delete=models.CASCADE)
    sale_item = models.ForeignKey(SaleItem, on_delete=models.SET_NULL, null=True, blank=True)

    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    batch = models.ForeignKey(Batch, on_delete=models.SET_NULL, null=True, blank=True)

    qty = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"ReturnItem x {self.qty}"


class PurchaseReturn(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.SET_NULL, null=True, blank=True)
    return_date = models.DateField(default=timezone.now)
    RETURN_TYPE = [
        ("NORMAL", "Normal Return"),
        ("SHORT_EXPIRY", "Short Expiry Return"),
    ]
    return_type = models.CharField(max_length=20, choices=RETURN_TYPE, default="NORMAL")
    reason = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"PurchaseReturn #{self.id} ({self.return_type})"


class PurchaseReturnItem(models.Model):
    purchase_return = models.ForeignKey(PurchaseReturn, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    batch = models.ForeignKey(Batch, on_delete=models.SET_NULL, null=True, blank=True)
    qty = models.PositiveIntegerField()

    def __str__(self):
        return f"PR Item x {self.qty}"


# ----------------------------
# CASHBOOK (simple cash in/out)
# ----------------------------

class CashEntry(models.Model):
    TYPE_CHOICES = [("IN", "Cash In"), ("OUT", "Cash Out")]

    entry_type = models.CharField(max_length=3, choices=TYPE_CHOICES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    title = models.CharField(max_length=200)  # e.g. "Electric bill", "Owner investment"
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.entry_type} - {self.amount} - {self.title}"
