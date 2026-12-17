"""Build explicitly curated, offline replays with reproducible evidence and calculations."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import ROOT
from src.demo import CASES, demo_docs
from src.documents import normalized, verify
from src.intelligence import change_scope, exposure, impact, ownership, scenario, snapshot
from src.schemas import Citation, Investigation


def build(case, updated, baseline):
    docs = demo_docs(case, updated, history=True)
    index = {doc.name: doc for doc in docs}
    events = []

    def cite(prefix, quote):
        doc = next(doc for name, doc in index.items() if name.startswith(prefix))
        location, _ = next((loc, passage) for loc, passage in doc.sections.items()
                           if normalized(quote) in normalized(passage))
        events.append(dict(tool="read_document", status="Recorded", detail=f"{doc.name} · {location}", seconds=None))
        return Citation(document=doc.id, version=doc.version, location=location, quote=quote)

    def finding(key, title, description, category, severity, evidence, action, status="Disputed"):
        return dict(key=key, title=title, description=description, category=category, severity=severity,
                    evidence_status=status, evidence=evidence, counterevidence=[], action=action, lawyer_review=True)

    def edge(source, target, relationship, evidence, status="Documented"):
        return dict(source=source, target=target, relationship=relationship, evidence=evidence, status=status)

    def ready(category, status, reason, evidence):
        return dict(category=category, status=status, reason=reason, evidence=evidence)

    resolved = []
    if case == "atlas":
        spa = cite("Share_Purchase", "Undisclosed tax liabilities do not exceed BRL 500,000")
        acquisition = cite("Share_Purchase", "will acquire 80% of Canopy Circuit Tecnologia")
        conditions = cite("Share_Purchase", "a certified ownership ledger")
        timing = cite("Share_Purchase", "The outside date is 31 August 2026.")
        disclosure = cite("Financial_Disclosure", "Previously disclosed tax exposure is BRL 300,000")
        tax = (cite("Updated_Tax", "Revised total unresolved tax exposure is BRL 450,000") if updated else
               cite("Tax_Assessment", "Total unresolved tax exposure is BRL 1,200,000. This includes the BRL 300,000 previously disclosed."))
        tax_context = (cite("Updated_Tax", "The update does not address accuracy at signing") if updated else
                       cite("Tax_Assessment", "The final amount and timing of payment remain open."))
        cap = cite("Shareholder", "Marina Vale holds 60%; Tomas Rios holds 25%; Elisa Nobre holds 15%.")
        register = [cite("Corporate", "Tomas Rios | 20"), cite("Corporate", "Elisa Nobre | 20")]
        approval = cite("Due_Diligence", "Elisa Nobre's signed approval remains outstanding.")
        regulatory = cite("Due_Diligence", "The regulatory review is incomplete.")
        amount = exposure(450000 if updated else 1200000, 300000, 500000)
        reconciliation = ownership(["Marina Vale", "Tomas Rios", "Elisa Nobre"], [60, 25, 15], [60, 20, 20])
        gap = int(amount["undisclosed"]) - int(amount["representation_limit"])
        financial = [
            f"The assessment totals BRL {int(amount['total']):,}. After the BRL 300,000 already disclosed, "
            f"BRL {int(amount['undisclosed']):,} remains.",
            f"That is BRL {abs(gap):,} {'above' if gap > 0 else 'below'} the BRL 500,000 limit in the agreement.",
        ]
        findings = [
            finding("tax", "Open tax exposure and representation", financial[0] + " " + financial[1],
                    "Tax documentation", "Medium" if updated else "High", [spa, disclosure, tax],
                    "Confirm the signing-date exposure, disclosure timing and scope of any seller protection."),
            finding("ownership", "Ownership schedules disagree",
                    "The shareholder agreement lists Tomas Rios at 25% and Elisa Nobre at 15%. "
                    "The ownership register lists each at 20%. Both sets of figures add up to 100%.",
                    "Ownership verification", "High", [cap, *register], "Obtain the certified ledger and transfer history."),
            finding("approval", "Signed shareholder approval missing", "The deal team is waiting for Elisa Nobre’s signature.",
                    "Required approvals", "High", [approval, conditions], "Obtain the signed consent or documented waiver.",
                    "Documented"),
            finding("regulatory", "Regulatory review outstanding", "Counsel is waiting for updated market information.",
                    "Outstanding legal questions", "Medium", [regulatory], "Ask local counsel for a written assessment.",
                    "Documented"),
        ]
        findings[0]["counterevidence"] = [tax_context]
        challenges = [dict(finding_key="tax", original=financial[0], supporting=[spa, disclosure, tax],
                           counterevidence=[tax_context],
                           interpretation="A revised assessment or later notice may change current exposure without determining the signing-date position.",
                           revised=("The lower assessment brings current risk to Medium. Check what was known at signing."
                                    if updated else "Keep this as High priority and check when the buyer was told."),
                           required="Assessment history, notice chronology, final disclosure schedules and counsel review.")]
        relationships = [
            edge("Alder Meridian Capital", "Canopy Circuit Tecnologia", "Proposed 80% acquisition", [acquisition]),
            edge("Canopy Circuit Tecnologia", "Brazil", "Target jurisdiction", [acquisition]),
            edge("Alder Meridian Capital", "United States", "Buyer jurisdiction", [acquisition]),
            edge("Share Purchase Agreement", "Canopy Circuit Tecnologia", "Acquisition contract", [acquisition]),
            edge("Tomas Rios", "Canopy Circuit Tecnologia", "Ownership disputed", [cap, register[0]]),
            edge("Elisa Nobre", "Canopy Circuit Tecnologia", "Ownership disputed", [cap, register[1]]),
            edge("Elisa Nobre", "Closing approval", "Consent pending", [approval]),
            edge("Share Purchase Agreement", "Tax exposure", "Potential representation issue", [spa, tax], "Inferred"),
        ]
        quality = [
            ready("Corporate documentation", "Incomplete", "Certified ledger pending.", [conditions]),
            ready("Ownership verification", "Incomplete", "The schedules conflict.", [cap, *register]),
            ready("Financial disclosures", "Satisfied", "Management tax disclosures are supplied.", [disclosure]),
            ready("Tax documentation", "Incomplete", "Exposure and timing require confirmation.", [tax]),
            ready("Required approvals", "Incomplete", "One signature remains outstanding.", [approval]),
            ready("Contractual obligations", "Satisfied", "Closing conditions and outside date are documented.", [conditions, timing]),
            ready("Closing conditions", "Incomplete", "Approval and regulatory work remain open.", [approval, regulatory]),
            ready("Outstanding legal questions", "Unresolved", "Filing analysis pending.", [regulatory]),
        ]
        summary = ("The new assessment lowers the current tax exposure. The team still needs to check what the seller knew at signing."
                   if updated else "The USD 18 million purchase still needs Elisa Nobre’s signature. "
                   "The ownership records disagree, and the undisclosed tax exposure is above the agreement’s limit.")
        contradictions = ["Ownership schedules assign five points differently to each minority holder."] + (
            [] if updated else ["Undisclosed tax exposure exceeds the representation threshold by BRL 400,000."])
        events.extend([
            dict(tool="calculate_exposure", status="Recorded", detail=amount, seconds=None),
            dict(tool="analyze_ownership", status="Recorded", detail=reconciliation, seconds=None),
            dict(tool="simulate_scenario", status="Recorded", detail=scenario("delay_days", "2026-06-30", "90"), seconds=None),
        ])
    else:
        warehouse = cite("Family_Asset", "Porto Warehouse | Portugal | 3200000 | 2026-03-31")
        warehouse_advice = (cite("Updated_International", "Confirmed Porto Warehouse valuation is EUR 3,200,000")
                            if updated else cite("International_Advisory", "EUR 2,750,000 as of 31 March 2026"))
        cap = cite("Family_Holding", "70% by Mira Serrin and 30% by Luca Serrin.")
        proposed = cite("Proposed_Succession", "50% to Mira Serrin, 30% to Luca Serrin and 20% to Inez Serrin.")
        current = cite("Proposed_Succession", "current ownership as 65% Mira Serrin and 35% Luca Serrin.")
        beneficiary = cite("Beneficiary", "Identity evidence and signed acknowledgment pending")
        tax = (cite("Updated_International", "Tax treatment and reporting remain unresolved") if updated else
               cite("International_Advisory", "Tax treatment, reporting obligations and eligibility for relief remain unresolved"))
        holdings = cite("Family_Holding", "holds Porto Warehouse and Luma Ceramic Works")
        findings = [
            finding("ownership", "Draft current ownership contradicts holding schedule",
                    "The current schedule shows 70/30, while the draft gives 65/35 and separately proposes 50/30/20.",
                    "Ownership verification", "High", [cap, current, proposed], "Obtain certified title and approval records."),
            finding("beneficiary", "Beneficiary identification incomplete",
                    "The file is missing Inez Serrin’s proof of identity and signed acknowledgment.",
                    "Required approvals", "Medium", [beneficiary], "Collect and verify the missing documents.", "Documented"),
            finding("tax", "Local tax and reporting questions remain open", "Three jurisdictions require written advice.",
                    "Outstanding legal questions", "High", [tax], "Obtain coordinated local assessments.", "Documented"),
        ]
        if updated:
            account = cite("Family_Asset", "Oriole Brokerage Account | United States | 1600000")
            revised = cite("Updated_International", "Oriole Brokerage Account at EUR 1,900,000")
            findings.append(finding("brokerage", "Brokerage valuation discrepancy", "Same-date values differ by EUR 300,000.",
                                    "Financial disclosures", "High", [account, revised],
                                    "Request the account statement and reconcile the valuation basis."))
            resolved = ["warehouse"]
        else:
            findings.append(finding("warehouse", "Warehouse valuation discrepancy",
                                    "The same asset and date show EUR 3,200,000 and EUR 2,750,000.",
                                    "Financial disclosures", "High", [warehouse, warehouse_advice],
                                    "Request the independent valuation and reconcile both schedules."))
        financial = ["EUR 3,200,000 warehouse figure confirmed. Brokerage amounts differ by EUR 300,000." if updated
                     else "EUR 450,000 difference between the two 31 March 2026 warehouse valuations."]
        challenges = [dict(finding_key="warehouse", original="Warehouse valuations disagree across same-date schedules.",
                           supporting=[warehouse, warehouse_advice], counterevidence=[warehouse_advice] if updated else [],
                           interpretation="The source schedules may use different inputs or contain a transcription error.",
                           revised="Recorded update attributes the original gap to a transcription error." if updated
                           else "Retain the discrepancy while the source valuation is requested.",
                           required="Independent valuation evidence and the signed source schedule.")]
        relationships = [
            edge("Mira Serrin", "Cedar Estuary Holdings", "70% stated existing interest", [cap]),
            edge("Luca Serrin", "Cedar Estuary Holdings", "30% stated existing interest", [cap]),
            edge("Cedar Estuary Holdings", "Porto Warehouse", "Current holding schedule", [holdings]),
            edge("Cedar Estuary Holdings", "Luma Ceramic Works", "Current holding schedule", [holdings]),
            edge("Porto Warehouse", "Portugal", "Asset jurisdiction", [warehouse]),
            edge("Inez Serrin", "Succession vehicle", "Proposed interest", [proposed], "Inferred"),
        ]
        quality = [
            ready("Ownership verification", "Incomplete", "Draft and current schedules disagree.", [cap, current]),
            ready("Financial disclosures", "Incomplete", financial[0], [warehouse, warehouse_advice]),
            ready("Required approvals", "Incomplete", "Beneficiary package incomplete.", [beneficiary]),
            ready("Outstanding legal questions", "Unresolved", "Local advice pending.", [tax]),
        ]
        summary = ("The new memo confirms the warehouse value. It also shows a different balance for the brokerage account."
                   if updated else "The family should confirm who owns the company today and check why two records "
                   "give different values for the same warehouse.")
        contradictions = [financial[0], "The draft current ownership differs from the existing holding schedule."]
    result = Investigation.model_validate(dict(
        summary=summary, findings=findings, financial=financial, contradictions=contradictions,
        outstanding=[item["action"] for item in findings], actions=[item["action"] for item in findings[:3]],
        limitations=["This review is based on sample records. Ask local counsel to check which legal rules apply.",
                     "The readiness score shows how complete the files are. A reviewer still needs to interpret them."],
        relationships=relationships, challenges=challenges, readiness=quality, resolved_keys=resolved,
    ))
    verify(result, {(doc.id, doc.version): doc.sections for doc in docs})
    latest = demo_docs(case, updated)
    plan = change_scope(snapshot(demo_docs(case)), latest, baseline) if baseline else None
    changes = None
    if updated:
        # The recording preserves unchanged baseline sections. The change report uses the selective subset.
        affected = set(plan["affected"])
        previous_keys = {item.key for item in baseline.findings}
        revised = result.model_copy(update={
            "findings": [item for item in result.findings if item.key in affected or item.key not in previous_keys]
        })
        changes = impact(baseline, revised, affected)
        events = [dict(tool="check_document_changes", status="Recorded", seconds=None, detail=plan)]
        target = CASES[case]["update"]
        events.append(dict(tool="read_document", status="Recorded", seconds=None, detail=target))
        if case == "atlas":
            events.append(dict(tool="calculate_exposure", status="Recorded", seconds=None, detail=amount))
    return dict(objective="Reassess changed evidence" if updated else "Assess evidence and transaction readiness",
                events=events, changes=changes, result=result.model_dump(mode="json")), result


def generate():
    directory = ROOT / "demo_data" / "recorded_runs"
    directory.mkdir(parents=True, exist_ok=True)
    for case in CASES:
        initial, baseline = build(case, False, None)
        updated, _ = build(case, True, baseline)
        for suffix, payload in [("", initial), ("-updated", updated)]:
            (directory / f"{case}{suffix}.json").write_text(
                json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    generate()

