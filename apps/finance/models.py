
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Invoice(models.Model):

    class Status(models.TextChoices):
        UNPAID = "unpaid", "Unpaid"
        PARTIALLY_PAID = "partially_paid", "Partially Paid"
        PAID = "paid", "Paid"
        CANCELLED = "cancelled", "Cancelled"

    invoice_number = models.CharField(
        max_length=30,
        unique=True,
        editable=False,
    )

    registration = models.ForeignKey(
        "players.PlayerRegistration",
        on_delete=models.PROTECT,
        related_name="invoices",
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )

    description = models.CharField(max_length=255)

    issue_date = models.DateField(default=timezone.localdate)
    due_date = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UNPAID,
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_invoices",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-issue_date", "-id"]

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            self.invoice_number = (
                f"INV-{uuid.uuid4().hex[:12].upper()}"
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return self.invoice_number

    @property
    def amount_paid(self):
        return self.payments.filter(
            status=Payment.Status.CONFIRMED
        ).aggregate(
            total=models.Sum("amount")
        )["total"] or 0

    @property
    def balance(self):
        return self.amount - self.amount_paid


class Payment(models.Model):

    class Method(models.TextChoices):
        CASH = "cash", "Cash"
        BANK = "bank", "Bank Transfer"
        MPESA = "mpesa", "M-Pesa"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        FAILED = "failed", "Failed"
        REVERSED = "reversed", "Reversed"

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name="payments",
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )

    method = models.CharField(
        max_length=20,
        choices=Method.choices,
    )

    reference = models.CharField(
        max_length=100,
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_payments",
    )

    payment_date = models.DateTimeField(default=timezone.now)
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        if self.amount is None or self.amount <= 0:
            raise ValidationError(
                {"amount": "Payment amount must be greater than zero."}
            )

        if self.invoice_id and self.status == self.Status.CONFIRMED:
            other_payments = Payment.objects.filter(
                invoice_id=self.invoice_id,
                status=self.Status.CONFIRMED,
            ).exclude(pk=self.pk)

            already_paid = sum(
                (payment.amount for payment in other_payments),
                start=self.amount * 0,
            )

            if already_paid + self.amount > self.invoice.amount:
                raise ValidationError(
                    {"amount": "Payment exceeds the outstanding invoice balance."}
                )

    def __str__(self):
        return f"{self.invoice.invoice_number} - {self.amount}"


class Receipt(models.Model):

    receipt_number = models.CharField(
        max_length=30,
        unique=True,
        editable=False,
    )

    payment = models.OneToOneField(
        Payment,
        on_delete=models.PROTECT,
        related_name="receipt",
    )

    issued_at = models.DateTimeField(default=timezone.now)

    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="issued_receipts",
    )

    def save(self, *args, **kwargs):
        if not self.receipt_number:
            self.receipt_number = (
                f"RCT-{uuid.uuid4().hex[:12].upper()}"
            )
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()

        if self.payment_id:
            if self.payment.status != Payment.Status.CONFIRMED:
                raise ValidationError(
                    "A receipt can only be issued for a confirmed payment."
                )

    def __str__(self):
        return self.receipt_number
