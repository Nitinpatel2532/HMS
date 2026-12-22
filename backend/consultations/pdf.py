"""Prescription PDF for a completed visit."""

from io import BytesIO
from xml.sax.saxutils import escape

from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BRAND = colors.HexColor("#0f766e")
MUTED = colors.HexColor("#64748b")
# Table cells without side padding, so text lines up with the paragraphs around them.
FLUSH = [("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]


def text(value):
    """Escape user text for a Paragraph and keep line breaks."""
    return escape(value or "").replace("\n", "<br/>")


def build_prescription_pdf(consultation):
    appointment = consultation.appointment
    patient = appointment.patient
    doctor = appointment.doctor

    styles = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=styles["Normal"], fontSize=10, leading=14)
    small = ParagraphStyle("small", parent=body, fontSize=8.5, leading=11, textColor=MUTED)
    heading = ParagraphStyle(
        "heading", parent=body, fontName="Helvetica-Bold", fontSize=10.5, spaceBefore=8, spaceAfter=2
    )
    right = ParagraphStyle("right", parent=body, alignment=TA_RIGHT)
    title = ParagraphStyle(
        "title", parent=body, fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=BRAND
    )

    story = []

    # Letterhead: hospital on the left, doctor on the right.
    hospital = [
        Paragraph(text(settings.HOSPITAL_NAME), title),
        Paragraph(f"{text(settings.HOSPITAL_ADDRESS)}<br/>{text(settings.HOSPITAL_PHONE)}", small),
    ]
    doctor_block = Paragraph(
        f"<b>Dr. {text(doctor.user.full_name)}</b><br/>"
        f"<font size=8.5 color='#64748b'>{text(doctor.qualification)}<br/>"
        f"{text(appointment.department.name)}</font>",
        right,
    )
    letterhead = Table([[hospital, doctor_block]], colWidths=["60%", "40%"])
    letterhead.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), *FLUSH]))
    story += [letterhead, Spacer(1, 4), HRFlowable(width="100%", thickness=1.2, color=BRAND)]

    # Patient line.
    age_gender = ", ".join(
        part for part in [f"{patient.age} yrs" if patient.age is not None else "", patient.get_gender_display()] if part
    )
    patient_rows = [
        [
            Paragraph(f"<b>Patient:</b> {text(patient.full_name or patient.email)}", body),
            Paragraph(f"<b>Date:</b> {appointment.date:%d %b %Y}", right),
        ],
        [
            Paragraph(
                f"<b>Age / Gender:</b> {text(age_gender) or '—'}"
                + (f" &nbsp; <b>Blood group:</b> {text(patient.blood_group)}" if patient.blood_group else ""),
                body,
            ),
            Paragraph(f"<b>Visit no.:</b> {appointment.pk}", right),
        ],
    ]
    patient_table = Table(patient_rows, colWidths=["65%", "35%"])
    patient_table.setStyle(TableStyle([("BOTTOMPADDING", (0, 0), (-1, -1), 2), *FLUSH]))
    story += [Spacer(1, 6), patient_table]

    vitals = [
        ("BP", consultation.blood_pressure, "mmHg"),
        ("Pulse", consultation.pulse, "/min"),
        ("Temp", consultation.temperature, "°F"),
        ("Weight", consultation.weight, "kg"),
        ("SpO2", consultation.spo2, "%"),
    ]
    vitals_text = " &nbsp;·&nbsp; ".join(
        f"<b>{label}</b> {text(str(value))} {unit}" for label, value, unit in vitals if value not in (None, "")
    )
    if vitals_text:
        story += [Spacer(1, 4), Paragraph(vitals_text, small)]

    story.append(Spacer(1, 4))
    for label, value in [("Symptoms", consultation.symptoms), ("Diagnosis", consultation.diagnosis)]:
        if value:
            story += [Paragraph(label, heading), Paragraph(text(value), body)]

    # Medicines.
    story.append(Paragraph("<font color='#0f766e'>Rx</font> &nbsp;Medicines", heading))
    medicines = list(consultation.medicines.all())
    if medicines:
        rows = [["#", "Medicine", "Dosage", "Duration", "Instructions"]]
        for i, item in enumerate(medicines, start=1):
            rows.append(
                [
                    str(i),
                    Paragraph(f"<b>{text(item.medicine)}</b>", body),
                    Paragraph(text(item.dosage), body),
                    Paragraph(text(item.duration), body),
                    Paragraph(text(item.instructions), body),
                ]
            )
        table = Table(rows, colWidths=[8 * mm, 62 * mm, 25 * mm, 25 * mm, None], repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 9),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("BACKGROUND", (0, 0), (-1, 0), BRAND),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(table)
    else:
        story.append(Paragraph("No medicines prescribed.", body))

    if consultation.advice:
        story += [Paragraph("Advice", heading), Paragraph(text(consultation.advice), body)]
    if consultation.follow_up_date:
        story += [
            Paragraph("Follow-up", heading),
            Paragraph(f"Please visit again on <b>{consultation.follow_up_date:%A, %d %b %Y}</b>.", body),
        ]

    story += [
        Spacer(1, 18 * mm),
        Paragraph(f"<b>Dr. {text(doctor.user.full_name)}</b>", right),
        Paragraph(text(doctor.qualification), ParagraphStyle("sig", parent=small, alignment=TA_RIGHT)),
        Spacer(1, 8 * mm),
        HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e1")),
        Paragraph(
            "This prescription was generated electronically. Take medicines only as advised by your doctor.",
            small,
        ),
    ]

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"Prescription {appointment.pk}",
        author=settings.HOSPITAL_NAME,
    )
    doc.build(story)
    return buffer.getvalue()
