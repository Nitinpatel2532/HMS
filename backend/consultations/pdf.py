"""Prescription PDF for a completed visit."""

from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

from myhospital.pdf import (
    BODY,
    HEADING,
    RIGHT,
    SMALL,
    SMALL_RIGHT,
    TABLE_STYLE,
    footer_note,
    letterhead,
    render,
    text,
    two_column,
)


def build_prescription_pdf(consultation):
    appointment = consultation.appointment
    patient = appointment.patient
    doctor = appointment.doctor

    story = letterhead(
        Paragraph(
            f"<b>Dr. {text(doctor.user.full_name)}</b><br/>"
            f"<font size=8.5 color='#64748b'>{text(doctor.qualification)}<br/>"
            f"{text(appointment.department.name)}</font>",
            RIGHT,
        )
    )

    age_gender = ", ".join(
        part
        for part in [f"{patient.age} yrs" if patient.age is not None else "", patient.get_gender_display()]
        if part
    )
    blood = f" &nbsp; <b>Blood group:</b> {text(patient.blood_group)}" if patient.blood_group else ""
    story += [
        Spacer(1, 6),
        two_column(
            [
                [
                    Paragraph(f"<b>Patient:</b> {text(patient.full_name or patient.email)}", BODY),
                    Paragraph(f"<b>Date:</b> {appointment.date:%d %b %Y}", RIGHT),
                ],
                [
                    Paragraph(f"<b>Age / Gender:</b> {text(age_gender) or '—'}{blood}", BODY),
                    Paragraph(f"<b>Visit no.:</b> {appointment.pk}", RIGHT),
                ],
            ]
        ),
    ]

    vitals = [
        ("BP", consultation.blood_pressure, "mmHg"),
        ("Pulse", consultation.pulse, "/min"),
        ("Temp", consultation.temperature, "°F"),
        ("Weight", consultation.weight, "kg"),
        ("SpO2", consultation.spo2, "%"),
    ]
    vitals_text = " &nbsp;·&nbsp; ".join(
        f"<b>{label}</b> {text(value)} {unit}" for label, value, unit in vitals if value not in (None, "")
    )
    if vitals_text:
        story += [Spacer(1, 4), Paragraph(vitals_text, SMALL)]

    story.append(Spacer(1, 4))
    for label, value in [("Symptoms", consultation.symptoms), ("Diagnosis", consultation.diagnosis)]:
        if value:
            story += [Paragraph(label, HEADING), Paragraph(text(value), BODY)]

    story.append(Paragraph("<font color='#0f766e'>Rx</font> &nbsp;Medicines", HEADING))
    medicines = list(consultation.medicines.all())
    if medicines:
        rows = [["#", "Medicine", "Dosage", "Duration", "Instructions"]]
        for i, item in enumerate(medicines, start=1):
            rows.append(
                [
                    str(i),
                    Paragraph(f"<b>{text(item.medicine)}</b>", BODY),
                    Paragraph(text(item.dosage), BODY),
                    Paragraph(text(item.duration), BODY),
                    Paragraph(text(item.instructions), BODY),
                ]
            )
        table = Table(rows, colWidths=[8 * mm, 62 * mm, 25 * mm, 25 * mm, None], repeatRows=1)
        table.setStyle(TableStyle(TABLE_STYLE))
        story.append(table)
    else:
        story.append(Paragraph("No medicines prescribed.", BODY))

    if consultation.advice:
        story += [Paragraph("Advice", HEADING), Paragraph(text(consultation.advice), BODY)]
    if consultation.follow_up_date:
        story += [
            Paragraph("Follow-up", HEADING),
            Paragraph(f"Please visit again on <b>{consultation.follow_up_date:%A, %d %b %Y}</b>.", BODY),
        ]

    story += [
        Spacer(1, 18 * mm),
        Paragraph(f"<b>Dr. {text(doctor.user.full_name)}</b>", RIGHT),
        Paragraph(text(doctor.qualification), SMALL_RIGHT),
        *footer_note(
            "This prescription was generated electronically. Take medicines only as advised by your doctor."
        ),
    ]
    return render(story, f"Prescription {appointment.pk}")
