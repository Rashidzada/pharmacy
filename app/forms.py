from django import forms
from django.forms import inlineformset_factory, modelformset_factory

from .models import (
    Product, Batch,
    Supplier, Purchase, PurchaseItem,
    Customer, Sale, SaleItem,
    CashEntry
)


# -------------------------
# PRODUCT LIST INLINE EDIT (FormSet)
# -------------------------

class ProductInlineForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["brand_name", "generic_name", "company_name", "category", "tax_percent"]

ProductFormSet = modelformset_factory(Product, form=ProductInlineForm, extra=0)


# -------------------------
# SIMPLE POS FORM
# -------------------------

class SimpleSaleForm(forms.ModelForm):
    # optional customer name for quick entry
    customer_name = forms.CharField(required=False, max_length=200)

    class Meta:
        model = Sale
        fields = ["payment_type", "bill_disc_amount", "bill_disc_percent", "notes"]


# -------------------------
# NORMAL CRUD FORMS
# -------------------------

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "brand_name", "generic_name", "company_name", "category", "barcode",
            "tax_percent", "sale_price_default", "reorder_level", "is_active"
        ]


class BatchForm(forms.ModelForm):
    class Meta:
        model = Batch
        fields = ["product", "batch_no", "expiry_date", "purchase_price", "sale_price", "qty_available"]


from django import forms
from .models import Purchase, Supplier

class PurchaseForm(forms.ModelForm):
    supplier_new = forms.CharField(
        required=False,
        max_length=200,
        label="Or type new supplier",
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Type new supplier (optional)"})
    )

    class Meta:
        model = Purchase
        fields = ["supplier", "supplier_new", "invoice_no", "purchase_date", "notes"]
        widgets = {
            "supplier": forms.Select(attrs={"class": "form-select"}),
            "invoice_no": forms.TextInput(attrs={"class": "form-control"}),
            "purchase_date": forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def clean(self):
        cleaned = super().clean()
        supplier = cleaned.get("supplier")
        supplier_new = (cleaned.get("supplier_new") or "").strip()

        if not supplier and not supplier_new:
            raise forms.ValidationError("Select a supplier OR type a new supplier name.")

        return cleaned

    def save(self, commit=True):
        obj = super().save(commit=False)

        supplier_new = (self.cleaned_data.get("supplier_new") or "").strip()
        if supplier_new:
            supplier, _ = Supplier.objects.get_or_create(name=supplier_new)
            obj.supplier = supplier

        if commit:
            obj.save()
        return obj

PurchaseItemFormSet = inlineformset_factory(
    Purchase, PurchaseItem,
    fields=[
        "product", "batch", "qty", "unit_price",
        "disc1_percent", "disc1_amount",
        "disc2_percent", "disc2_amount",
        "tax_percent"
    ],
    extra=3,
    can_delete=True
)


class SaleForm(forms.ModelForm):
    class Meta:
        model = Sale
        fields = ["customer", "payment_type", "bill_disc_percent", "bill_disc_amount", "notes"]


SaleItemFormSet = inlineformset_factory(
    Sale, SaleItem,
    fields=[
        "product", "manual_name", "batch", "qty",
        "unit_price", "tax_percent",
        "disc_percent", "disc_amount",
    ],
    extra=5,
    can_delete=True
)


class CashEntryForm(forms.ModelForm):
    class Meta:
        model = CashEntry
        fields = ["entry_type", "amount", "title", "note"]
