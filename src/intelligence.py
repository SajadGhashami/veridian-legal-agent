import re
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

WEIGHTS = {
    "Corporate documentation": 15, "Ownership verification": 15, "Financial disclosures": 10,
    "Tax documentation": 15, "Required approvals": 15, "Contractual obligations": 10,
    "Closing conditions": 10, "Outstanding legal questions": 10,
}
SEVERITY = ["Informational", "Low", "Medium", "High", "Critical"]


def readiness(items):
    by_category = {item.category: item for item in items}
    rows = []
    for category, weight in WEIGHTS.items():
        item = by_category.get(category)
        status = item.status if item else "Unresolved"
        if status == "Satisfied" and not item.evidence:
            status = "Unresolved"
        score = {"Satisfied": 1, "Incomplete": 0.5, "Unresolved": 0}[status] * weight
        rows.append(dict(Category=category, Weight=weight, Status=status, Points=score,
                         Reason=item.reason if item else "Evidence has yet to be assessed."))
    return sum(item["Points"] for item in rows), rows


def number(value):
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        raise ValueError("A valid number is required.") from None
    if not result.is_finite() or abs(result) > 10**15:
        raise ValueError("Number outside supported range.")
    return result


def exposure(total, disclosed, limit):
    total, disclosed, limit = map(number, (total, disclosed, limit))
    if min(total, disclosed, limit) < 0 or disclosed > total:
        raise ValueError("Enter nonnegative amounts with disclosed exposure at most the total.")
    undisclosed = total - disclosed
    return dict(total=str(total), disclosed=str(disclosed), undisclosed=str(undisclosed),
                representation_limit=str(limit), excess=str(max(undisclosed - limit, 0)))


def ownership(labels, first, second):
    if len(labels) != len(first) or len(first) != len(second) or len(set(labels)) != len(labels):
        raise ValueError("Each owner needs one value in each source.")
    first, second = [list(map(number, values)) for values in (first, second)]
    if any(not 0 <= entry <= 100 for entry in first + second):
        raise ValueError("Percentages must be between zero and 100.")
    return dict(first_total=str(sum(first)), second_total=str(sum(second)),
                owners=[dict(owner=owner, first=str(a), second=str(b), delta_points=str(b - a))
                        for owner, a, b in zip(labels, first, second)])


def scenario(kind, baseline, change):
    if kind == "delay_days":
        days = number(change)
        if days != int(days) or abs(days) > 3650:
            raise ValueError("Enter a whole day adjustment within ten years.")
        before = date.fromisoformat(baseline)
        after = before + timedelta(days=int(days))
        difference = f"{days:+} days"
    elif kind == "percentage":
        before = number(baseline)
        percent = number(change)
        if before < 0 or not -100 <= percent <= 10000:
            raise ValueError("Enter a nonnegative baseline and a valid percentage change.")
        after = (before * (1 + percent / 100)).quantize(Decimal("0.01"))
        difference = str(after - before)
    elif kind in ("approval_missing", "deadline_missed"):
        before, after, difference = baseline, kind.replace("_", " "), "Condition requires review"
    else:
        raise ValueError("Unsupported scenario.")
    return dict(original=str(before), hypothetical=str(after), difference=difference,
                limitation="Hypothetical. Review the controlling terms, amendments, approvals and available remedies.")


def snapshot(docs):
    return {doc.id: {"version": doc.version, "digest": doc.digest, "name": doc.name} for doc in docs}


def change_scope(before, docs, previous):
    current = snapshot(docs)
    changed = {key for key in current.keys() & before.keys() if current[key]["digest"] != before[key]["digest"]}
    added = current.keys() - before.keys()
    removed = before.keys() - current.keys()
    affected = set()
    for item in previous.findings:
        if any(c.document in changed | removed for c in item.evidence + item.counterevidence):
            affected.add(item.key)
        # New evidence has no historical citations. Triage by topic and make it available for review.
        words = set(re.findall(r"[a-z]{4,}", (item.title + " " + item.category).lower()))
        for doc in docs:
            if doc.id in added:
                counts = set(re.findall(r"[a-z]{4,}", (doc.name + " " + " ".join(doc.sections.values())).lower()))
                if len(words & counts) >= 2 or item.category.casefold() in " ".join(doc.sections.values()).casefold():
                    affected.add(item.key)
    scope = changed | added
    for item in previous.findings:
        if item.key in affected:
            scope.update(c.document for c in item.evidence + item.counterevidence if c.document in current)
    return dict(changed=sorted(changed), added=sorted(added), removed=sorted(removed),
                affected=sorted(affected), documents=sorted(scope))


def impact(previous, updated, affected):
    old = {item.key: item for item in previous.findings}
    new = {item.key: item for item in updated.findings} if updated else {}
    affected = set(affected)
    resolved = set(updated.resolved_keys) & affected if updated else set()
    names = lambda keys, source: [source[key].title for key in sorted(keys)]
    return {
        "New risks": names(new.keys() - old.keys(), new),
        "Resolved risks": names(resolved, old),
        "Increased risks": names({k for k in new.keys() & old.keys()
                                  if SEVERITY.index(new[k].severity) > SEVERITY.index(old[k].severity)}, new),
        "Findings requiring reassessment": names(affected - resolved - new.keys(), old),
        "Reassessed findings": names(affected & new.keys(), new),
        "Unaffected findings": names(old.keys() - affected - new.keys(), old),
    }



