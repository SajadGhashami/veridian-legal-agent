import json

from .config import ROOT
from .documents import make_document, verify
from .schemas import Investigation

CASES = {
    "atlas": dict(name="Project Atlas", area="Cross-border M&A", jurisdictions="United States · Brazil",
                  description="An American investor plans to acquire 80% of a Brazilian technology company.",
                  update="Updated_Tax_Assessment.pdf", replaces="Tax_Assessment_Notice.pdf"),
    "heritage": dict(name="Project Heritage", area="Family succession", jurisdictions="Brazil · United States · Portugal",
                     description="A family is reorganizing business and asset ownership across three jurisdictions.",
                     update="Updated_International_Memorandum.pdf",
                     replaces="International_Advisory_Memorandum.pdf"),
}

CASE_MILESTONES = {
    "atlas": [
        ("2026-05-12", "Sale agreement drafted", "Recorded", "Share_Purchase_Agreement.pdf",
         "The draft sets the price and lists what the parties need before closing."),
        ("2026-05-20", "Tax exposure reported", "Recorded", "Tax_Assessment_Notice.pdf",
         "The seller reports BRL 1.2 million in unresolved tax exposure."),
        ("2026-05-25", "Missing signature flagged", "Recorded", "Due_Diligence_Correspondence.docx",
         "The deal team is still waiting for Elisa Nobre’s signed consent."),
        ("2026-06-18", "Tax assessment revised", "New evidence", "Updated_Tax_Assessment.pdf",
         "The revised assessment puts unresolved tax exposure at BRL 450,000."),
        ("2026-06-30", "Target closing", "Planned", "Share_Purchase_Agreement.pdf",
         "This is the proposed closing date in the draft agreement."),
        ("2026-08-31", "Outside date", "Planned", "Share_Purchase_Agreement.pdf",
         "The draft names this as the outside date. Any extension requires a written agreement."),
    ],
    "heritage": [
        ("2026-03-31", "Asset values recorded", "Recorded", "Family_Asset_Register.csv",
         "The asset register gives the Porto warehouse a value of EUR 3.2 million."),
        ("2026-04-10", "Family plan drafted", "Recorded", "Proposed_Succession_Plan.docx",
         "The draft proposes how to transfer the businesses and the warehouse."),
        ("2026-04-18", "Different value reported", "Recorded", "International_Advisory_Memorandum.pdf",
         "An adviser’s note values the same warehouse at EUR 2.75 million."),
        ("2026-05-20", "Warehouse value confirmed", "New evidence", "Updated_International_Memorandum.pdf",
         "The revised note confirms EUR 3.2 million and flags a difference in the brokerage account."),
    ],
}


def case_timeline(case, updated=False):
    return [milestone for milestone in CASE_MILESTONES[case] if updated or milestone[2] != "New evidence"]


def demo_docs(case, updated=False, history=False):
    details = CASES[case]
    docs = []
    for path in sorted((ROOT / "demo_data" / case).iterdir()):
        if path.name == details["update"]:
            if updated:
                docs.append(make_document(details["replaces"], path.name, 2, path.read_bytes()))
        elif path.name != details["replaces"] or not updated or history:
            docs.append(make_document(path.name, path.name, 1, path.read_bytes()))
    return docs


def recorded(case, updated=False):
    path = ROOT / "demo_data" / "recorded_runs" / f"{case}{'-updated' if updated else ''}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    docs = {(d.id, d.version): d.sections for d in demo_docs(case, updated, history=True)}
    return data, verify(Investigation.model_validate(data["result"]), docs)

