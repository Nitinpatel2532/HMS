"""Invoice / receipt PDF."""

from django.utils import timezone
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

from myhospital.pdf import (
    BODY,
    FLUSH,
    HEADING,
    RIGHT,
    TABLE_STYLE,
    footer_note,
    letterhead,
    render,
    text,
    two_column,
)


def rupees(amount):
    # Helvetica has no rupee sign, so write "Rs." on the PDF.
    return f"Rs. {amount:,.2f}"


def build_invoice_pdf(invoice):
    patient = invoice.patient
    paid = invoice.status == invoice.Status.PAID
    heading = "RECEIPT" if paid else "INVOICE"
    status_colour = {"PAID": "#15803d", "UNPAID": "#b45309", "CANCELLED": "#64748b"}[invoice.status]

    story = letterhead(
        Paragraph(
            f"<font size=16><b>{heading}</b></font><br/>"
            f"<font size=9>{text(invoice.number)}</font><br/>"
            f"<font size=9 color='{status_colour}'><b>{text(invoice.get_status_display()).upper()}</b></font>",
            RIGHT,
        )
    )

    created = timezone.localtime(invoice.created_at)
    rows = [
        [
            Paragraph(f"<b>Bill to:</b> {text(patient.full_name or patient.email)}", BODY),
            Paragraph(f"<b>Date:</b> {created:%d %b %Y}", RIGHT),
        ],
        [
            Paragraph(f"<b>Mobile:</b> {text(patient.phone) or '—'}", BODY),
            Paragraph(f"<b>Patient ID:</b> {patient.pk}", RIGHT),
        ],
    ]
    if invoice.appointment_id:
        a = invoice.appointment
        rows.append(
            [
                Paragraph(
                    f"<b>Visit:</b> Dr. {text(a.doctor.user.full_name)}, {text(a.department.name)}, "
                    f"{a.date:%d %b %Y}",
                    BODY,
                ),
                Paragraph(f"<b>Visit no.:</b> {a.pk}", RIGHT),
            ]
        )
    story += [Spacer(1, 6), two_column(rows), Spacer(1, 8)]

    table_rows = [["#", "Description", "Qty", "Rate", "Amount"]]
    for i, item in enumerate(invoice.items.all(), start=1):
        table_rows.append(
            [
                str(i),
                Paragraph(text(item.description), BODY),
                str(item.quantity),
                Paragraph(rupees(item.unit_price), RIGHT),
                Paragraph(rupees(item.amount), RIGHT),
            ]
        )
    items = Table(table_rows, colWidths=[8 * mm, None, 14 * mm, 30 * mm, 32 * mm], repeatRows=1)
    items.setStyle(TableStyle([*TABLE_STYLE, ("ALIGN", (2, 0), (-1, -1), "RIGHT")]))
    story.append(items)

    totals = [[Paragraph("Subtotal", RIGHT), Paragraph(rupees(invoice.subtotal), RIGHT)]]
    if invoice.discount:
        totals.append([Paragraph("Discount", RIGHT), Paragraph(f"- {rupees(invoice.discount)}", RIGHT)])
    totals.append(
        [Paragraph("<b>Total</b>", RIGHT), Paragraph(f"<b>{rupees(invoice.total)}</b>", RIGHT)]
    )
    totals_table = Table(totals, colWidths=[None, 40 * mm])
    totals_table.setStyle(TableStyle([*FLUSH, ("TOPPADDING", (0, 0), (-1, -1), 2)]))
    story += [Spacer(1, 6), totals_table]

    if paid:
        paid_at = timezone.localtime(invoice.paid_at)
        story += [
            Paragraph("Payment", HEADING),
            Paragraph(
                f"Paid by <b>{text(invoice.get_payment_method_display())}</b> on {paid_at:%d %b %Y, %I:%M %p}.",
                BODY,
            ),
        ]
    if invoice.notes:
        story += [Paragraph("Notes", HEADING), Paragraph(text(invoice.notes), BODY)]

    story += footer_note("This is a computer-generated bill and does not need a signature.")
    return render(story, invoice.number)
