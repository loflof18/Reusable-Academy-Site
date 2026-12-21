from django.urls import path

from . import views

app_name = "finance"

urlpatterns = [
    path(
        "invoices/<int:invoice_id>/pdf/",
        views.invoice_pdf,
        name="invoice_pdf",
    ),
    path(
        "receipts/<int:receipt_id>/pdf/",
        views.receipt_pdf,
        name="receipt_pdf",
    ),
]