from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),

    path("products/", views.product_list, name="product_list"),
    path("products/add/", views.product_create, name="product_create"),

    path("batches/", views.batch_list, name="batch_list"),
    path("batches/add/", views.batch_create, name="batch_create"),

    path("purchases/", views.purchase_list, name="purchase_list"),
    path("purchases/add/", views.purchase_create, name="purchase_create"),

    path("sales/", views.sale_list, name="sale_list"),
    path("sales/add/", views.sale_create, name="sale_create"),

    path("expiry/", views.expiry_alerts, name="expiry_alerts"),

    path("reports/daily/", views.reports_daily, name="reports_daily"),
    path("reports/monthly/", views.reports_monthly, name="reports_monthly"),

    path("cash/", views.cash_list, name="cash_list"),
    path("cash/add/", views.cash_create, name="cash_create"),
    path("sales/<int:sale_id>/invoice/", views.sale_invoice, name="sale_invoice"),
    path("sales/", views.sale_list, name="sale_list"),
    path("sales/add/", views.sale_create, name="sale_create"),
]
