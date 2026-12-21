
from django import forms
from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from .models import Invoice, Payment, Receipt
from .services import confirm_payment


class InvoiceAdminForm(forms.ModelForm):

    class Meta:
        model = Invoice
        fields = "__all__"

    def clean_registration(self):
        registration = self.cleaned_data["registration"]

        from apps.players.models import PlayerRegistration

        if registration.status != PlayerRegistration.Status.APPROVED:
            raise forms.ValidationError(
                "Invoices can only be created for approved registrations."
            )

        return registration


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    form = InvoiceAdminForm

    list_display = (
        "invoice_number",
        "registration",
        "amount",
        "status",
        "issue_date",
        "due_date",
    )

    list_filter = (
        "status",
        "issue_date",
        "due_date",
    )

    search_fields = (
        "invoice_number",
        "registration__player__first_name",
        "registration__player__last_name",
    )

    readonly_fields = (
        "invoice_number",
        "status",
        "created_by",
        "created_at",
        "updated_at",
    )

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))

        # Once a payment is confirmed, protect the invoice's
        # financial details from subsequent alteration.
        if obj and obj.payments.filter(
            status=Payment.Status.CONFIRMED
        ).exists():
            fields.extend([
                "registration",
                "amount",
                "description",
                "issue_date",
                "due_date",
            ])

        return fields


@admin.action(description="Confirm selected pending payments and issue receipts")
def confirm_selected_payments(modeladmin, request, queryset):
    confirmed_count = 0

    for payment in queryset:
        try:
            confirm_payment(
                payment=payment,
                reviewer=request.user,
            )
            confirmed_count += 1

        except ValidationError as error:
            modeladmin.message_user(
                request,
                f"{payment}: {error}",
                level=messages.ERROR,
            )

    if confirmed_count:
        modeladmin.message_user(
            request,
            f"{confirmed_count} payment(s) confirmed and receipt(s) issued.",
            level=messages.SUCCESS,
        )


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = (
        "invoice",
        "amount",
        "method",
        "reference",
        "status",
        "payment_date",
        "recorded_by",
    )

    list_filter = (
        "method",
        "status",
        "payment_date",
    )

    search_fields = (
        "invoice__invoice_number",
        "reference",
        "invoice__registration__player__first_name",
        "invoice__registration__player__last_name",
    )

    readonly_fields = (
        "status",
        "recorded_by",
        "created_at",
    )

    actions = [confirm_selected_payments]

    def has_change_permission(self, request, obj=None):
        if obj and obj.status == Payment.Status.CONFIRMED:
            return False

        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        # Preserve the financial audit trail.
        return False

    def save_model(self, request, obj, form, change):
        if not change:
            obj.recorded_by = request.user

        super().save_model(request, obj, form, change)


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):

    list_display = (
        "receipt_number",
        "payment",
        "issued_at",
        "issued_by",
    )

    search_fields = (
        "receipt_number",
        "payment__invoice__invoice_number",
    )

    readonly_fields = (
        "receipt_number",
        "payment",
        "issued_at",
        "issued_by",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
