import io
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_pdf_report(analysis: dict) -> bytes:
    """Phase 7: Generate a downloadable PDF compatibility report using ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        rightMargin=48,
        leftMargin=48,
        topMargin=48,
        bottomMargin=48,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=20,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#0284c7"),
        spaceBefore=14,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["BodyText"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#1e293b"),
    )

    nlp = analysis.get("nlp", {})
    semantic = analysis.get("semantic", {})
    llm = analysis.get("llm", {})
    scoring = analysis.get("scoring", {})

    elements = [
        Paragraph("AI Resume Compatibility Report", title_style),
        Paragraph(
            f"<b>Resume:</b> {analysis.get('filename', 'N/A')} &nbsp;|&nbsp; "
            f"<b>Words:</b> {analysis.get('resume_word_count', 0)}",
            body_style,
        ),
        Spacer(1, 12),
    ]

    score_data = [
        ["Metric", "Score"],
        ["Overall Compatibility", f"{scoring.get('overall_score', 0)}% ({scoring.get('verdict', 'N/A')})"],
        ["Keyword Match Score", f"{nlp.get('keyword_score', 0)}%"],
        ["Semantic Similarity", f"{semantic.get('semantic_score', 0)}%"],
        ["Skill Coverage", f"{nlp.get('skill_coverage', 0)}%"],
    ]
    table = Table(score_data, colWidths=[240, 240])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                ("TOPPADDING", (0, 0), (-1, 0), 8),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f8fafc")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("PADDING", (0, 1), (-1, -1), 7),
            ]
        )
    )
    elements.append(table)

    if llm.get("summary"):
        elements.append(Paragraph("Executive Summary", heading_style))
        elements.append(Paragraph(llm["summary"], body_style))

    matched = ", ".join(nlp.get("matched_skills", [])) or "None"
    missing = ", ".join(nlp.get("missing_skills", [])) or "None"
    elements.append(Paragraph("Skills Breakdown", heading_style))
    elements.append(Paragraph(f"<b>Matched Skills:</b> {matched}", body_style))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(f"<b>Missing Skills:</b> {missing}", body_style))

    gaps = llm.get("experience_gaps", [])
    if gaps:
        elements.append(Paragraph("Experience Gaps", heading_style))
        for gap in gaps:
            elements.append(Paragraph(f"• {gap}", body_style))

    recs = llm.get("recommendations", [])
    if recs:
        elements.append(Paragraph("Personalized Recommendations", heading_style))
        for rec in recs:
            elements.append(Paragraph(f"• {rec}", body_style))

    doc.build(elements)
    return buffer.getvalue()
