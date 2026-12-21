
from io import BytesIO
import re
from xml.sax.saxutils import escape

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from apps.core.models import SiteSettings
from .models import Invoice, Payment, Receipt


def _is_academy_admin(user):
    return (
        user.is_authenticated
        and (
            user.is_superuser
            or user.is_staff
            or getattr(user, "role", None) == "academy_admin"
        )
    )


def _can_access_invoice(user, invoice):
    if _is_academy_admin(user):
        return True

    return (
        getattr(user, "role", None) == "guardian"
        and invoice.registration.player.guardian_relationships.filter(
            guardian__user=user
        ).exists()
    )


def _get_branding():
    settings = SiteSettings.objects.first()

    if not settings:
        return {
            "name": "Football Academy",
            "tagline": "",
            "logo": None,
            "primary": colors.HexColor("#022648"),
            "secondary": colors.HexColor("#61c612"),
            "email": "",
            "phone": "",
            "address": "",
            "website": "",
        }

    def safe_color(value, fallback):
        if value and re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            return colors.HexColor(value)
        return colors.HexColor(fallback)

    logo = None

    if settings.logo:
        try:
            with settings.logo.open("rb") as logo_file:
                logo = logo_file.read()
        except (OSError, ValueError):
            logo = None

    return {
        "name": settings.academy_name,
        "tagline": settings.tagline,
        "logo": logo,
        "primary": safe_color(settings.primary_color, "#022648"),
        "secondary": safe_color(settings.secondary_color, "#61c612"),
        "email": settings.contact_email,
        "phone": settings.contact_phone,
        "address": settings.physical_address,
        "website": settings.website,
    }


def _document_styles(branding):
    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="DocumentTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            textColor=branding["primary"],
            spaceAfter=12,
        )
    )

    return styles


def _branding_header(branding, styles):
    identity = [
        Paragraph(
            escape(branding["name"]),
            ParagraphStyle(
                "AcademyName",
                parent=styles["Heading1"],
                textColor=branding["primary"],
                spaceAfter=4,
            ),
        )
    ]

    if branding["tagline"]:
        identity.append(
            Paragraph(escape(branding["tagline"]), styles["Normal"])
        )

    logo = ""

    if branding["logo"]:
        try:
            logo = Image(
                BytesIO(branding["logo"]),
                width=28 * mm,
                height=22 * mm,
                kind="proportional",
            )
        except Exception:
            logo = ""

    header = Table(
        [[logo, identity]],
        colWidths=[35 * mm, 130 * mm],
    )

    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 0), (-1, -1), 2, branding["secondary"]),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))

    story = [header, Spacer(1, 14)]

    contact_parts = [
        branding["address"],
        branding["phone"],
        branding["email"],
        branding["website"],
    ]

    contact_text = " | ".join(
        escape(str(part)) for part in contact_parts if part
    )

    if contact_text:
        story.extend([
            Paragraph(contact_text, styles["Normal"]),
            Spacer(1, 18),
        ])

    return story


def _pdf_response(filename, story, branding):
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=15 * mm,
        bottomMargin=20 * mm,
    )

    document.build(story)

    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/pdf",
    )

    response["Content-Disposition"] = (
        f'attachment; filename="{filename}"'
    )

    buffer.close()
    return response


@login_required
def invoice_pdf(request, invoice_id):
    invoice = get_object_or_404(
        Invoice.objects.select_related(
            "registration__player",
            "registration__season",
            "registration__age_group",
            "created_by",
        ),
        pk=invoice_id,
    )

    if not _can_access_invoice(request.user, invoice):
        return HttpResponseForbidden(
            "You are not authorized to view this invoice."
        )

    branding = _get_branding()
    styles = _document_styles(branding)

    story = _branding_header(branding, styles)

    story.extend([
        Paragraph("INVOICE", styles["DocumentTitle"]),
        Paragraph(
            f"<b>Invoice Number:</b> {escape(invoice.invoice_number)}",
            styles["Normal"],
        ),
        Paragraph(
            f"<b>Issue Date:</b> {invoice.issue_date}",
            styles["Normal"],
        ),
        Paragraph(
            f"<b>Due Date:</b> {invoice.due_date}",
            styles["Normal"],
        ),
        Spacer(1, 12),
        Paragraph("PLAYER AND REGISTRATION DETAILS", styles["Heading2"]),
    ])

    player = invoice.registration.player

    story.extend([
        Paragraph(
            f"<b>Player:</b> {escape(player.first_name)} "
            f"{escape(player.last_name)}",
            styles["Normal"],
        ),
        Paragraph(
            f"<b>Season:</b> {escape(invoice.registration.season.name)}",
            styles["Normal"],
        ),
        Paragraph(
            f"<b>Age Group:</b> "
            f"{escape(invoice.registration.age_group.name)}",
            styles["Normal"],
        ),
        Spacer(1, 16),
    ])

    invoice_data = [
        ["Description", "Amount (KSh)"],
        [escape(invoice.description), f"{invoice.amount:,.2f}"],
        ["Amount Paid", f"{invoice.amount_paid:,.2f}"],
        ["Outstanding Balance", f"{invoice.balance:,.2f}"],
        ["Status", invoice.get_status_display()],
    ]

    table = Table(invoice_data, colWidths=[100 * mm, 55 * mm])

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), branding["primary"]),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("LINEBELOW", (0, 0), (-1, 0), 2, branding["secondary"]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 1), (1, -1), "RIGHT"),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#EAF0F5")),
    ]))

    story.extend([
        table,
        Spacer(1, 24),
        Paragraph(
            "Thank you for choosing our academy.",
            styles["Normal"],
        ),
    ])

    return _pdf_response(
        f"{invoice.invoice_number}.pdf",
        story,
        branding,
    )


@login_required
def receipt_pdf(request, receipt_id):
    receipt = get_object_or_404(
        Receipt.objects.select_related(
            "payment__invoice__registration__player",
            "payment__recorded_by",
            "issued_by",
        ),
        pk=receipt_id,
    )

    payment = receipt.payment
    invoice = payment.invoice

    if payment.status != Payment.Status.CONFIRMED:
        return HttpResponseForbidden(
            "A receipt is only available for confirmed payments."
        )

    if not _can_access_invoice(request.user, invoice):
        return HttpResponseForbidden(
            "You are not authorized to view this receipt."
        )

    branding = _get_branding()
    styles = _document_styles(branding)
    player = invoice.registration.player

    story = _branding_header(branding, styles)

    story.extend([
        Paragraph("PAYMENT RECEIPT", styles["DocumentTitle"]),
        Paragraph(
            f"<b>Receipt Number:</b> {escape(receipt.receipt_number)}",
            styles["Normal"],
        ),
        Paragraph(
            f"<b>Issued:</b> {receipt.issued_at:%d %B %Y, %H:%M}",
            styles["Normal"],
        ),
        Spacer(1, 16),
        Paragraph("PAYMENT DETAILS", styles["Heading2"]),
    ])

    receipt_data = [
        ["Description", "Details"],
        [
            "Player",
            f"{escape(player.first_name)} {escape(player.last_name)}",
        ],
        ["Invoice", escape(invoice.invoice_number)],
        ["Payment Method", payment.get_method_display()],
        ["Payment Reference", escape(payment.reference or "Not provided")],
        [
            "Payment Date",
            payment.payment_date.strftime("%d %B %Y, %H:%M"),
        ],
        ["Amount Received", f"KSh {payment.amount:,.2f}"],
        ["Payment Status", payment.get_status_display()],
    ]

    table = Table(receipt_data, colWidths=[55 * mm, 100 * mm])

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), branding["primary"]),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("LINEBELOW", (0, 0), (-1, 0), 2, branding["secondary"]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 9),
    ]))

    story.extend([
        table,
        Spacer(1, 24),
        Paragraph(
            "Thank you. This document confirms receipt of the payment.",
            styles["Normal"],
        ),
    ])

    return _pdf_response(
        f"{receipt.receipt_number}.pdf",
        story,
        branding,
    )
