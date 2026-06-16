"""Export generators: CSV, JSON, Excel (openpyxl), PDF (reportlab)."""
import csv
import io
import json

_POST_COLUMNS = [
    "caption", "platform", "posted_at", "likes", "comments", "saves",
    "shares", "reach", "engagement_rate", "composite_score", "media_url",
]

def export_csv(posts: list[dict]) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=_POST_COLUMNS, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(posts)
    return buf.getvalue().encode("utf-8")

def export_json(posts: list[dict]) -> bytes:
    return json.dumps(posts, ensure_ascii=False, default=str, indent=2).encode("utf-8")

_EXCEL_COL_WIDTHS = {
    "caption": 50, "platform": 12, "posted_at": 22, "likes": 10,
    "comments": 10, "saves": 10, "shares": 10, "reach": 12,
    "engagement_rate": 18, "composite_score": 18, "media_url": 40,
}

def export_excel(posts: list[dict]) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = Workbook()
    ws = wb.active
    ws.title = "Posts"
    header_fill = PatternFill("solid", fgColor="1E293B")
    header_font = Font(color="BA55D3", bold=True)

    for col_idx, col in enumerate(_POST_COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col)
        cell.font      = header_font
        cell.fill      = header_fill
        cell.alignment = Alignment(horizontal="center")
        ws.column_dimensions[cell.column_letter].width = _EXCEL_COL_WIDTHS.get(col, 14)

    for row_idx, post in enumerate(posts, start=2):
        for col_idx, col in enumerate(_POST_COLUMNS, start=1):
            ws.cell(row=row_idx, column=col_idx, value=post.get(col, ""))

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()

def export_pdf(posts: list[dict], client_name: str = "Client Report") -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=2*cm, rightMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    orchid = colors.HexColor("#BA55D3")

    title_style = ParagraphStyle("Title", parent=styles["Heading1"],
                                 textColor=orchid, fontSize=18, spaceAfter=12)
    sub_style   = ParagraphStyle("Sub", parent=styles["Normal"],
                                 textColor=colors.grey, fontSize=10, spaceAfter=8)

    elems = [
        Paragraph("Rased — Social Analytics Report", title_style),
        Paragraph(f"Client: {client_name} | Top {len(posts)} Posts", sub_style),
        Spacer(1, 0.4*cm),
    ]

    table_data = [["#", "Caption", "Platform", "Score", "Engagement%",
                   "Likes", "Comments", "Saves", "Reach"]]
    for i, p in enumerate(posts, start=1):
        caption_short = (p.get("caption") or "")[:50]
        table_data.append([
            str(i), caption_short, p.get("platform", ""),
            f"{p.get('composite_score', 0):.4f}",
            f"{p.get('engagement_rate', 0):.1f}%",
            str(p.get("likes", 0)), str(p.get("comments", 0)),
            str(p.get("saves", 0)), str(p.get("reach", 0)),
        ])

    col_widths = [1*cm, 6*cm, 2.5*cm, 2*cm, 2.5*cm, 1.5*cm, 2*cm, 1.5*cm, 1.5*cm]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
        ("TEXTCOLOR",  (0, 0), (-1, 0), orchid),
        ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",   (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
        ("GRID",       (0, 0), (-1, -1), 0.3, colors.lightgrey),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elems.append(t)

    # AI insights section
    from xml.sax.saxutils import escape as _xml_escape
    elems.append(Spacer(1, 0.6*cm))
    elems.append(Paragraph("AI Insights — Top Posts", title_style))
    for i, p in enumerate(posts[:5], start=1):
        why = p.get("why_it_worked")
        if why:
            if isinstance(why, str):
                try:
                    why = json.loads(why)
                except Exception:
                    pass
            insight_text = (
                " | ".join(f"{_xml_escape(str(k))}: {_xml_escape(str(v))}"
                           for k, v in why.items())
                if isinstance(why, dict) else _xml_escape(str(why))
            )
        else:
            insight_text = "Analysis pending"
        caption_safe = _xml_escape((p.get("caption") or "")[:60])
        elems.append(Paragraph(
            f"<b>#{i} {caption_safe}</b><br/>{insight_text}",
            styles["Normal"]
        ))
        elems.append(Spacer(1, 0.2*cm))

    doc.build(elems)
    return buf.getvalue()
