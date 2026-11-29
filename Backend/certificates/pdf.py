"""
Render a Certificate to an A4 PDF with reportlab.

Everything printed comes from `cert.snapshot` (frozen at issue time) plus the
certificate's own fields. The QR code links to the public verification page.
Only Latin-1 characters are used so the built-in Helvetica font renders them.
"""

from datetime import datetime
from decimal import Decimal
from io import BytesIO
from xml.sax.saxutils import escape

from django.conf import settings
from django.utils import timezone
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

NAVY = colors.HexColor("#1a3a6b")
GOLD = colors.HexColor("#f4a700")
GREY = colors.HexColor("#6b7280")
LIGHT = colors.HexColor("#f3f4f6")


def verify_url(cert):
    return f"{settings.FRONTEND_URL}/verify-certificate/{cert.verification_code}"


def _num(value):
    """'150.0000' → '150'; None → '-'."""
    if value in (None, ""):
        return "-"
    return format(Decimal(value).normalize(), "f")


def _date(value):
    return value.strftime("%d %b %Y") if value else "-"


def _dt(iso):
    if not iso:
        return "-"
    return timezone.localtime(datetime.fromisoformat(iso)).strftime("%d %b %Y, %H:%M")


def _qr(data, size=34 * mm):
    widget = QrCodeWidget(data, barLevel="M")
    x1, y1, x2, y2 = widget.getBounds()
    drawing = Drawing(size, size, transform=[size / (x2 - x1), 0, 0, size / (y2 - y1), 0, 0])
    drawing.add(widget)
    return drawing


_VALUE_STYLE = ParagraphStyle("kv_value", fontName="Helvetica", fontSize=9, leading=11)


def _kv_table(rows, col_widths):
    # Value cells (columns 1 and 3) become Paragraphs so long text wraps
    rows = [
        [Paragraph(escape(c), _VALUE_STYLE) if i in (1, 3) and isinstance(c, str) else c
         for i, c in enumerate(row)]
        for row in rows
    ]
    table = Table(rows, colWidths=col_widths)
    table.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Helvetica", 9),
        ("FONT", (0, 0), (0, -1), "Helvetica-Bold", 9),
        ("FONT", (2, 0), (2, -1), "Helvetica-Bold", 9),
        ("TEXTCOLOR", (0, 0), (0, -1), GREY),
        ("TEXTCOLOR", (2, 0), (2, -1), GREY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
    ]))
    return table


def _section(title, styles):
    return Paragraph(title.upper(), styles["section"])


def _page_frame(canvas, doc):
    """Border, header band and footer on every page."""
    w, h = A4
    canvas.saveState()
    canvas.setStrokeColor(NAVY)
    canvas.setLineWidth(2)
    canvas.rect(10 * mm, 10 * mm, w - 20 * mm, h - 20 * mm)
    canvas.setFillColor(NAVY)
    canvas.rect(10 * mm, h - 32 * mm, w - 20 * mm, 22 * mm, stroke=0, fill=1)
    canvas.setFillColor(GOLD)
    canvas.rect(10 * mm, h - 33.5 * mm, w - 20 * mm, 1.5 * mm, stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 16)
    canvas.drawCentredString(w / 2, h - 20 * mm, "MeasureSure")
    canvas.setFont("Helvetica", 9)
    canvas.drawCentredString(
        w / 2, h - 26 * mm, "Online Verification System for Weighing & Measuring Instruments"
    )
    canvas.setFillColor(GREY)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawCentredString(
        w / 2, 13 * mm,
        "This is a computer-generated certificate and does not require a physical signature. "
        "Verify its authenticity by scanning the QR code.",
    )
    canvas.restoreState()


def render_certificate_pdf(cert) -> bytes:
    snap = cert.snapshot
    inst = snap["instrument"]
    owner = snap["owner"]
    insp = snap.get("inspection") or {}
    unit = inst.get("unit") or ""
    u = f" {unit}" if unit else ""

    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle("title", parent=base["Title"], fontSize=20, textColor=NAVY,
                                spaceAfter=2 * mm),
        "sub": ParagraphStyle("sub", parent=base["Normal"], alignment=TA_CENTER, fontSize=9,
                              textColor=GREY),
        "section": ParagraphStyle("section", parent=base["Normal"], fontName="Helvetica-Bold",
                                  fontSize=9.5, textColor=NAVY, spaceBefore=5 * mm,
                                  spaceAfter=2 * mm),
        "body": ParagraphStyle("body", parent=base["Normal"], fontSize=9.5, leading=13),
        "small": ParagraphStyle("small", parent=base["Normal"], fontSize=8, textColor=GREY,
                                leading=10),
        "status": ParagraphStyle("status", parent=base["Normal"], alignment=TA_CENTER,
                                 fontName="Helvetica-Bold", fontSize=13, textColor=colors.white),
    }

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm, topMargin=40 * mm, bottomMargin=22 * mm,
        title=f"Certificate of Verification {cert.certificate_number}",
        author="MeasureSure",
    )
    width = A4[0] - 40 * mm
    story = []

    story.append(Paragraph("CERTIFICATE OF VERIFICATION", styles["title"]))
    story.append(Paragraph(
        f"Certificate No. <b>{cert.certificate_number}</b> &nbsp;|&nbsp; "
        f"Request {snap.get('request_reference', '-')}", styles["sub"]))
    story.append(Spacer(1, 4 * mm))

    # Revoked certificates still download, but say so prominently
    if cert.status in (cert.Status.REVOKED, cert.Status.SUPERSEDED, cert.Status.EXPIRED):
        banner = Table([[Paragraph(f"{cert.get_status_display().upper()}", styles["status"])]],
                       colWidths=[width])
        bg = colors.HexColor("#b91c1c") if cert.status == cert.Status.REVOKED else GREY
        banner.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg),
                                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
        story += [banner, Spacer(1, 3 * mm)]

    story.append(Paragraph(
        "This is to certify that the weighing / measuring instrument described below has been "
        "inspected and verified, and was found to perform within the maximum permissible errors "
        "applicable to it on the date of inspection.", styles["body"]))

    cw = [32 * mm, width / 2 - 32 * mm, 32 * mm, width / 2 - 32 * mm]

    story.append(_section("Validity", styles))
    story.append(_kv_table([
        ["Issued on", _date(cert.valid_from), "Valid until", _date(cert.valid_until)],
    ], cw))

    story.append(_section("Owner", styles))
    story.append(_kv_table([
        ["Name", owner.get("name") or "-", "Organization", owner.get("organization") or "-"],
    ], cw))

    capacity = ", ".join(p for p in [
        inst.get("max_capacity") and f"Max {_num(inst['max_capacity'])}{u}",
        inst.get("min_capacity") and f"Min {_num(inst['min_capacity'])}{u}",
        inst.get("scale_interval") and f"e = {_num(inst['scale_interval'])}{u}",
    ] if p) or "-"

    story.append(_section("Instrument", styles))
    story.append(_kv_table([
        ["Instrument", inst.get("name") or "-", "Category", inst.get("category_display") or "-"],
        ["Manufacturer", inst.get("manufacturer") or "-", "Model", inst.get("model_number") or "-"],
        ["Serial No.", inst.get("serial_number") or "-",
         "Accuracy class", inst.get("accuracy_class_display") or "-"],
        ["Capacity", capacity, "Place of use", inst.get("location") or "-"],
    ], cw))

    if insp:
        story.append(_section("Inspection", styles))
        story.append(_kv_table([
            ["Inspected on", _dt(insp.get("completed_at") or insp.get("scheduled_at")),
             "Officer", insp.get("officer") or "-"],
            ["Result", (insp.get("result") or "-").upper(), "Location", insp.get("location") or "-"],
            ["Seal / stamp no.", insp.get("seal_number") or "-",
             "Type", snap.get("verification_type_display") or "Initial verification"],
        ], cw))

        readings = insp.get("readings") or []
        if readings:
            hu = f" ({unit})" if unit else ""
            rows = [[f"Reference{hu}", f"Indicated{hu}", f"Error{hu}", f"MPE (+/-){hu}", "Result"]]
            for r in readings:
                err = Decimal(r["error"]) if r.get("error") is not None else None
                rows.append([
                    _num(r.get("reference_value")), _num(r.get("indicated_value")),
                    ("+" if err and err > 0 else "") + _num(r.get("error")),
                    _num(r.get("mpe")),
                    "Within MPE" if r.get("within_mpe") else "Exceeds MPE",
                ])
            t = Table(rows, colWidths=[width / 5] * 5, repeatRows=1)
            t.setStyle(TableStyle([
                ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8.5),
                ("FONT", (0, 1), (-1, -1), "Helvetica", 8.5),
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
                ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#d1d5db")),
                ("ALIGN", (0, 0), (3, -1), "RIGHT"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            story.append(Spacer(1, 2 * mm))
            story.append(t)

    # Signature block + QR side by side
    issuer = cert.issued_by.get_full_name() or cert.issued_by.username
    sign = [
        Paragraph("<b>Approved by</b>", styles["body"]),
        Paragraph(escape(issuer), styles["body"]),
        Paragraph(f"on {_dt(cert.issued_at.isoformat())}", styles["small"]),
        Spacer(1, 4 * mm),
        Paragraph(f"Verification code:<br/><font face='Courier'>{cert.verification_code}</font>",
                  styles["small"]),
        Paragraph(f"Verify online: {verify_url(cert)}", styles["small"]),
    ]
    qr_block = [_qr(verify_url(cert)), Paragraph("Scan to verify", styles["sub"])]
    footer = Table([[sign, qr_block]], colWidths=[width - 42 * mm, 42 * mm])
    footer.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
                                ("ALIGN", (1, 0), (1, 0), "CENTER")]))
    story += [Spacer(1, 8 * mm), footer]

    doc.build(story, onFirstPage=_page_frame, onLaterPages=_page_frame)
    return buf.getvalue()
