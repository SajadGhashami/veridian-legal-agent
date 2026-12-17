import csv
import io
import sys
from pathlib import Path

from docx import Document as Word
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

NOTICE = "Sample record — for demonstration only."
FILES = {
    "atlas": {
        "Share_Purchase_Agreement.pdf": ("Share Purchase Agreement", [
            "Execution draft | Project Atlas | 12 May 2026",
            "1. Parties. Alder Meridian Capital (United States) will acquire 80% of Canopy Circuit Tecnologia (Brazil) from its existing holders.",
            "2. Consideration. The aggregate base purchase price is USD 18,000,000, payable at closing subject to adjustment.",
            "3. Tax representation. Undisclosed tax liabilities do not exceed BRL 500,000 as of signing. Sellers must disclose material developments before closing.",
            "4. Closing conditions. Deliver executed consent from every required holder, a certified ownership ledger and counsel's written regulatory clearance assessment.",
            "5. Timing. Target closing is 30 June 2026. The outside date is 31 August 2026. Any extension requires a written agreement. Review the complete agreement before assessing remedies.",
            "6. Disclosure schedules. Tax exposures disclosed before execution are excluded from the contractual definition of undisclosed tax liabilities, subject to legal review.",
        ]),
        "Shareholder_Agreement.pdf": ("Shareholder Agreement", [
            "Project Atlas | Consolidated reference copy | 2 December 2025",
            "1. Capital schedule. Marina Vale holds 60%; Tomas Rios holds 25%; Elisa Nobre holds 15%.",
            "2. Transfer restrictions. Written consent from all three holders is required for a transfer of control. A proposed waiver circulated by email remains a draft.",
            "3. Amendments. This agreement may be superseded by a signed amendment and updated corporate records.",
        ]),
        "Corporate_Ownership_Register.csv": ("Corporate ownership register", [
            ["Notice", "Holder", "Voting interest (%)", "Effective date", "Status"],
            [NOTICE, "Marina Vale", 60, "2026-05-06", "Certified copy pending"],
            [NOTICE, "Tomas Rios", 20, "2026-05-06", "Certified copy pending"],
            [NOTICE, "Elisa Nobre", 20, "2026-05-06", "Certified copy pending"],
        ]),
        "Financial_Disclosure_Report.pdf": ("Financial Disclosure Report", [
            "Project Atlas | Management schedules | 30 April 2026",
            "1. Management accounts. FY2025 revenue was BRL 32,400,000. Operating liabilities excluding disputed taxes were BRL 4,800,000.",
            "2. Tax schedule. Previously disclosed tax exposure is BRL 300,000 for the disputed 2024 assessment.",
            "3. Cutoff. Management figures are unaudited and do not include adjustments received after the reporting date.",
        ]),
        "Tax_Assessment_Notice.pdf": ("Tax Assessment Summary", [
            "Project Atlas | Seller-prepared diligence memorandum | 20 May 2026",
            "1. Total unresolved tax exposure is BRL 1,200,000. This includes the BRL 300,000 previously disclosed.",
            "2. Seller disputes parts of the assessment. The final amount and timing of payment remain open.",
            "3. Open item. Confirm when sellers received the expanded assessment and when they notified the buyer.",
        ]),
        "Due_Diligence_Correspondence.docx": ("Due Diligence Correspondence", [
            "From Rowan Finch, transaction coordinator | To Atlas diligence team | 25 May 2026",
            "Executed consents are on file for Marina Vale and Tomas Rios. Elisa Nobre's signed approval remains outstanding.",
            "The regulatory review is incomplete. Local counsel has requested updated market information before addressing whether a filing is required.",
            "Please obtain a certified ownership ledger, clarification of the tax assessment timeline and the final disclosure schedules.",
            "The proposed closing date remains 30 June 2026 for planning purposes.",
        ]),
        "Updated_Tax_Assessment.pdf": ("Updated Tax Assessment Summary", [
            "Project Atlas | Seller-prepared diligence memorandum | 18 June 2026",
            "1. Revised total unresolved tax exposure is BRL 450,000, including the BRL 300,000 previously disclosed.",
            "2. The reduction follows partial administrative reconsideration. BRL 450,000 remains open and subject to review.",
            "3. The update does not address accuracy at signing, the date of notice to the buyer, or any related contractual remedy.",
        ]),
    },
    "heritage": {
        "Family_Asset_Register.csv": ("Family asset register", [
            ["Notice", "Asset", "Jurisdiction", "Value EUR", "Valuation date", "Current owner"],
            [NOTICE, "Porto Warehouse", "Portugal", 3200000, "2026-03-31", "Cedar Estuary Holdings"],
            [NOTICE, "Luma Ceramic Works", "Brazil", 5400000, "2026-03-31", "Cedar Estuary Holdings"],
            [NOTICE, "Oriole Brokerage Account", "United States", 1600000, "2026-03-31", "Mira Serrin"],
        ]),
        "Family_Holding_Structure.pdf": ("Family Holding Structure", [
            "Project Heritage | Existing ownership | 31 March 2026",
            "1. Cedar Estuary Holdings is owned 70% by Mira Serrin and 30% by Luca Serrin.",
            "2. Cedar Estuary Holdings holds Porto Warehouse and Luma Ceramic Works. Mira Serrin personally holds the Oriole Brokerage Account.",
            "3. No transfer to a succession vehicle has taken effect. Property title and shareholder records remain to be certified.",
        ]),
        "Proposed_Succession_Plan.docx": ("Proposed Succession Plan", [
            "Project Heritage | Working draft | 10 April 2026",
            "Transfer of business interests and the Porto Warehouse to a succession vehicle is proposed. This draft is unsigned.",
            "The proposal allocates future interests 50% to Mira Serrin, 30% to Luca Serrin and 20% to Inez Serrin.",
            "The draft background schedule describes current ownership as 65% Mira Serrin and 35% Luca Serrin.",
            "No asset should transfer before local advisers assess reporting and tax consequences in Brazil, the United States and Portugal.",
        ]),
        "Beneficiary_Register.csv": ("Beneficiary register", [
            ["Notice", "Beneficiary", "Identity status", "Evidence"],
            [NOTICE, "Mira Serrin", "Verified", "Identity record on file"],
            [NOTICE, "Luca Serrin", "Verified", "Identity record on file"],
            [NOTICE, "Inez Serrin", "Incomplete", "Identity evidence and signed acknowledgment pending"],
        ]),
        "International_Advisory_Memorandum.pdf": ("International Advisory Memorandum", [
            "Project Heritage | Advisory coordination note | 18 April 2026",
            "1. Porto Warehouse is valued at EUR 2,750,000 as of 31 March 2026 in the adviser schedule.",
            "2. Tax treatment, reporting obligations and eligibility for relief remain unresolved in Brazil, the United States and Portugal.",
            "3. Do not rely on proposed interests as evidence of current title. Obtain independent valuations and local written advice.",
        ]),
        "Updated_International_Memorandum.pdf": ("Updated International Advisory Memorandum", [
            "Project Heritage | Advisory coordination note | 20 May 2026",
            "1. Confirmed Porto Warehouse valuation is EUR 3,200,000 as of 31 March 2026. The earlier EUR 2,750,000 figure was a transcription error.",
            "2. The adviser schedule lists the Oriole Brokerage Account at EUR 1,900,000 as of 31 March 2026, against EUR 1,600,000 in the asset register.",
            "3. Tax treatment and reporting remain unresolved in Brazil, the United States and Portugal.",
        ]),
    },
}


def pdf(title, lines):
    from xml.sax.saxutils import escape

    output = io.BytesIO()
    styles = getSampleStyleSheet()
    styles["Title"].textColor = HexColor("#122824")
    story = [Paragraph(escape(title), styles["Title"]), Paragraph(escape(NOTICE), styles["Italic"]),
             Spacer(1, 18)]
    for line in lines:
        story.extend([Paragraph(escape(line), styles["BodyText"]), Spacer(1, 10)])
    SimpleDocTemplate(output, title=title, author="Veridian Legal Intelligence").build(story)
    return output.getvalue()


def generate():
    from src.config import ROOT
    for case, files in FILES.items():
        directory = ROOT / "demo_data" / case
        directory.mkdir(parents=True, exist_ok=True)
        for filename, (title, lines) in files.items():
            target = directory / filename
            if target.suffix == ".pdf":
                target.write_bytes(pdf(title, lines))
            elif target.suffix == ".docx":
                word = Word()
                word.add_heading(title, 0)
                word.add_paragraph(NOTICE)
                for line in lines:
                    word.add_paragraph(line)
                word.save(target)
            else:
                with target.open("w", encoding="utf-8", newline="") as output:
                    csv.writer(output).writerows(lines)


if __name__ == "__main__":
    generate()

