
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum

from .models import Invoice, Payment, Receipt
from apps.players.models import PlayerRegistration


@transaction.atomic
def create_invoice(registration, amount, due_date, description, creator):
    """
    Create an invoice for an approved player registration.
    """

    registration = PlayerRegistration.objects.select_for_update().get(
        pk=registration.pk
    )

    if registration.status != PlayerRegistration.Status.APPROVED:
        raise ValidationError(
            "An invoice can only be created for an approved registration."
        )

    invoice = Invoice(
        registration=registration,
        amount=amount,
        due_date=due_date,
        description=description,
        created_by=creator,
    )

    invoice.full_clean()
    invoice.save()

    return invoice


@transaction.atomic
def refresh_invoice_status(invoice):
    """
    Recalculate invoice status from confirmed payments.
    """

    invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)

    total_paid = invoice.payments.filter(
        status=Payment.Status.CONFIRMED
    ).aggregate(total=Sum("amount"))["total"] or 0

    if total_paid > invoice.amount:
        raise ValidationError(
            "Confirmed payments exceed the invoice amount."
        )

    if total_paid == invoice.amount:
        invoice.status = Invoice.Status.PAID
    elif total_paid > 0:
        invoice.status = Invoice.Status.PARTIALLY_PAID
    else:
        invoice.status = Invoice.Status.UNPAID

    invoice.save(update_fields=["status", "updated_at"])

    return invoice


@transaction.atomic
def issue_receipt(payment, issuer):
    """
    Issue one receipt for a confirmed payment.
    """

    payment = Payment.objects.select_for_update().get(pk=payment.pk)

    if payment.status != Payment.Status.CONFIRMED:
        raise ValidationError(
            "A receipt can only be issued for a confirmed payment."
        )

    receipt, created = Receipt.objects.get_or_create(
        payment=payment,
        defaults={"issued_by": issuer},
    )

    if created:
        receipt.full_clean()
        receipt.save()

    return receipt


@transaction.atomic
def record_manual_payment(
    invoice,
    amount,
    method,
    recorded_by,
    reference="",
    notes="",
):
    """
    Record a manual payment as confirmed and issue its receipt.
    """

    invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)

    if invoice.status == Invoice.Status.CANCELLED:
        raise ValidationError(
            "Payments cannot be recorded against a cancelled invoice."
        )

    payment = Payment(
        invoice=invoice,
        amount=amount,
        method=method,
        reference=reference,
        status=Payment.Status.CONFIRMED,
        recorded_by=recorded_by,
        notes=notes,
    )

    payment.full_clean()
    payment.save()

    refresh_invoice_status(invoice)

    receipt = issue_receipt(payment, recorded_by)

    return payment, receipt


@transaction.atomic
def confirm_payment(payment, reviewer):
    """
    Confirm a pending payment and issue its receipt.
    """

    payment = Payment.objects.select_for_update().get(pk=payment.pk)

    if payment.status != Payment.Status.PENDING:
        raise ValidationError(
            "Only pending payments can be confirmed."
        )

    invoice = Invoice.objects.select_for_update().get(
        pk=payment.invoice_id
    )

    if invoice.status == Invoice.Status.CANCELLED:
        raise ValidationError(
            "Payments cannot be confirmed against a cancelled invoice."
        )

    payment.status = Payment.Status.CONFIRMED
    payment.full_clean()
    payment.save(update_fields=["status"])

    refresh_invoice_status(invoice)

    receipt = issue_receipt(payment, reviewer)

    return payment, receipt
