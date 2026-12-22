"""Shared look for the hospital's PDFs (prescriptions, invoices)."""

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
GRID = colors.HexColor("#cbd5e1")
STRIPE = colors.HexColor("#f1f5f9")
# Table cells without side padding, so text lines up with the paragraphs around them.
FLUSH = [("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]


def text(value):
    """Escape user text for a Paragraph and keep line breaks."""
    return escape(str(value or "")).replace("\n", "<br/>")


_base = getSampleStyleSheet()["Normal"]
BODY = ParagraphStyle("body", parent=_base, fontSize=10, leading=14)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.5, leading=11, textColor=MUTED)
SMALL_RIGHT = ParagraphStyle("small_right", parent=SMALL, alignment=TA_RIGHT)
HEADING = ParagraphStyle(
    "heading", parent=BODY, fontName="Helvetica-Bold", fontSize=10.5, spaceBefore=8, spaceAfter=2
)
RIGHT = ParagraphStyle("right", parent=BODY, alignment=TA_RIGHT)
TITLE = ParagraphStyle(
    "title", parent=BODY, fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=BRAND
)

# Header row in brand colour, light stripes, thin grid.
TABLE_STYLE = [
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, 0), 9),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("BACKGROUND", (0, 0), (-1, 0), BRAND),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, STRIPE]),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("GRID", (0, 0), (-1, -1), 0.25, GRID),
    ("TOPPADDING", (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
]


def letterhead(right_block):
    """Hospital name and contact on the left, `right_block` (a Paragraph) on the right."""
    hospital = [
        Paragraph(text(settings.HOSPITAL_NAME), TITLE),
        Paragraph(f"{text(settings.HOSPITAL_ADDRESS)}<br/>{text(settings.HOSPITAL_PHONE)}", SMALL),
    ]
    table = Table([[hospital, right_block]], colWidths=["60%", "40%"])
    table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), *FLUSH]))
    return [table, Spacer(1, 4), HRFlowable(width="100%", thickness=1.2, color=BRAND)]


def two_column(rows, widths=("65%", "35%")):
    """Rows of [left, right] paragraphs, flush with the page margins."""
    table = Table(rows, colWidths=list(widths))
    table.setStyle(TableStyle([("BOTTOMPADDING", (0, 0), (-1, -1), 2), *FLUSH]))
    return table


def footer_note(message):
    return [
        Spacer(1, 8 * mm),
        HRFlowable(width="100%", thickness=0.5, color=GRID),
        Paragraph(message, SMALL),
    ]


def render(story, title):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=title,
        author=settings.HOSPITAL_NAME,
    )
    doc.build(story)
    return buffer.getvalue()
