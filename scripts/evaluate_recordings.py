"""Evaluate offline reference recordings. This is not a live model benchmark."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import ROOT
from src.demo import demo_docs, recorded
from src.documents import citations, validate_citation
from src.intelligence import change_scope, snapshot


def fraction(numerator, denominator):
    return round(numerator / denominator, 3) if denominator else None


def evaluate():
    fixtures = json.loads((ROOT / "tests" / "expected_findings.json").read_text(encoding="utf-8"))
    results = {}
    for case, expected in fixtures.items():
        first = None
        for updated in (False, True):
            phase = "updated" if updated else "initial"
            data, output = recorded(case, updated)
            key = f"{case}-{phase}"
            expected_keys = set(expected[f"{phase}_keys"])
            returned_keys = {f.key for f in output.findings}
            docs = {(doc.id, doc.version): doc.sections for doc in demo_docs(case, updated, True)}
            cited = list(citations(output))
            numbers = expected[f"{phase}_numbers"]
            financial = " ".join(output.financial)
            missing = set(expected["missing_evidence_keys"])
            item = dict(
                recall=fraction(len(expected_keys & returned_keys), len(expected_keys)),
                precision=fraction(len(expected_keys & returned_keys), len(returned_keys)),
                citation_accuracy=fraction(sum(validate_citation(c, docs) for c in cited), len(cited)),
                numerical_accuracy=fraction(sum(n in financial for n in numbers), len(numbers)),
                uncited_fact_finding_rate=fraction(
                    sum(f.evidence_status in ("Documented", "Disputed") and not f.evidence for f in output.findings),
                    len(output.findings)),
                missing_evidence_recall=fraction(sum(f.key in missing and bool(f.action) for f in output.findings), len(missing)),
                tool_calls=len(data["events"]),
                tool_calls_per_expected_finding=fraction(len(data["events"]), len(expected_keys)),
            )
            if first:
                plan = change_scope(snapshot(demo_docs(case)), demo_docs(case, True), first)
                expected_affected = set(expected["expected_reassessed"])
                affected = set(plan["affected"])
                item["change_impact_recall"] = fraction(len(affected & expected_affected), len(expected_affected))
                item["change_impact_precision"] = fraction(len(affected & expected_affected), len(affected))
                item["resolution_exact"] = set(output.resolved_keys) == set(expected["expected_resolved"])
                item["new_findings_exact"] = returned_keys - {f.key for f in first.findings} == set(expected["expected_new"])
            first = output
            results[key] = item
    return results


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))

