import io
from xml.sax.saxutils import escape

from docx import Document as Word
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from .intelligence import readiness


def cite_line(cite):
    return f"{cite.document} · v{cite.version} · {cite.location} — “{cite.quote}”"


def sections(matter, result, details):
    score, rows = readiness(result.readiness)
    yield "Executive summary", [result.summary]
    yield "Matter overview", [matter] + [str(value) for value in details.values() if value]
    yield "Risk register", [f"{f.severity} · {f.title} ({f.evidence_status}). {f.description} "
                            f"Action: {f.action} Qualified review: {'required' if f.lawyer_review else 'flag not set'}."
                            for f in result.findings]
    yield "Supporting evidence", [f"{f.title} — {cite_line(cite)}"
                                  for f in result.findings for cite in f.evidence]
    yield "Financial exposure", result.financial
    yield "Contradictions", result.contradictions
    yield "Alternative interpretations", [
        f"{c.original} {c.interpretation} {c.revised} Additional evidence: {c.required}"
        for c in result.challenges
    ] + [cite_line(cite) for f in result.findings for cite in f.counterevidence] + [
        cite_line(cite) for c in result.challenges for cite in c.counterevidence]
    yield "Evidence readiness", [f"{score:g}/100"] + [f"{r['Category']} — {r['Status']}. {r['Reason']}" for r in rows]
    yield "Outstanding requirements", result.outstanding
    yield "Recommended next actions", result.actions
    yield "Limitations", result.limitations


def export(kind, matter, result, *, details=None):
    output = io.BytesIO()
    details = details or {}
    brand = "Veridian Legal Intelligence"
    if kind == "docx":
        word = Word()
        word.add_paragraph(brand, style="Subtitle")
        word.add_heading(matter, 0)
        word.add_paragraph("Investigation briefing")
        for heading, items in sections(matter, result, details):
            word.add_heading(heading, level=1)
            for item in items or ["None recorded."]:
                word.add_paragraph(item)
        word.save(output)
    elif kind == "pdf":
        styles = getSampleStyleSheet()
        styles["Title"].textColor = colors.HexColor("#122824")
        styles["Heading2"].textColor = colors.HexColor("#24594D")
        story = [Paragraph(brand, styles["Normal"]), Paragraph(escape(matter), styles["Title"]),
                 Paragraph("Investigation briefing", styles["Italic"]), Spacer(1, 12)]
        for heading, items in sections(matter, result, details):
            story.append(Paragraph(heading, styles["Heading2"]))
            for item in items or ["None recorded."]:
                story.extend([Paragraph(escape(item), styles["BodyText"]), Spacer(1, 5)])

        def footer(canvas, doc):
            canvas.setStrokeColor(colors.HexColor("#C8B58B"))
            canvas.line(72, 49, doc.pagesize[0] - 72, 49)
            canvas.setFont("Helvetica", 8)
            canvas.drawRightString(doc.pagesize[0] - 72, 36, str(doc.page))

        SimpleDocTemplate(output, title=matter, author=brand).build(story, onFirstPage=footer, onLaterPages=footer)
    else:
        raise ValueError("Unsupported report format.")
    return output.getvalue()

