import json
import re
from datetime import date
from time import perf_counter
from typing import Literal

from . import intelligence as math


def register(docs, max_tools, callback, events):
    from agents import function_tool

    indexed = {(doc.id, doc.version): doc for doc in docs}
    current = {}
    for doc in docs:
        if doc.id not in current or current[doc.id].version < doc.version:
            current[doc.id] = doc

    def execute(name, operation, summarize=None):
        if len(events) >= max_tools:
            raise PermissionError("Tool budget exhausted.")
        started = perf_counter()
        event = dict(tool=name, status="Running", seconds=0, detail="")
        events.append(event)
        callback(event.copy())
        try:
            result = operation()
            event.update(status="Completed", detail=summarize(result) if summarize else "Analysis returned")
            return json.dumps(result, ensure_ascii=False)
        except (KeyError, ValueError, PermissionError, OverflowError):
            event.update(status="Rejected", detail="Input unavailable or outside the allowed scope")
            return json.dumps({"error": "Input unavailable or outside the allowed scope."})
        finally:
            event["seconds"] = round(perf_counter() - started, 3)
            callback(event.copy())

    def read(identifier, version, location, offset=0):
        if identifier not in current or offset < 0:
            raise PermissionError()
        doc = indexed[(identifier, version)] if version else current[identifier]
        body = doc.sections[location]
        return dict(document=doc.id, version=doc.version, location=location, text=body[offset:offset + 2800],
                    next_offset=offset + 2800 if len(body) > offset + 2800 else None)

    def search(query):
        terms = set(re.findall(r"[^\W_]+", query.casefold()[:400])) - {
            "a", "and", "in", "is", "of", "the", "to", "was", "what",
        }
        hits = []
        for doc in current.values():
            for location, body in doc.sections.items():
                matches = terms.intersection(re.findall(r"[^\W_]+", body.casefold()))
                if matches:
                    first = re.search(r"\b(?:" + "|".join(map(re.escape, matches)) + r")\b",
                                      body, flags=re.IGNORECASE)
                    start = max(0, first.start() - 300) if first else 0
                    hits.append((len(matches), dict(document=doc.id, version=doc.version, location=location,
                                                   text=body[start:start + 1400], offset=start)))
        return [hit for _, hit in sorted(hits, key=lambda item: -item[0])[:8]]

    @function_tool(failure_error_function=None)
    def list_documents(offset: int = 0) -> str:
        """List up to 20 authorized files from a zero-based offset, with location and version metadata."""
        def page():
            if offset < 0:
                raise ValueError()
            visible = list(current.values())
            return [
                dict(id=d.id, version=d.version, name=d.name, locations=list(d.sections)[:20],
                     location_count=len(d.sections),
                     previous_versions=sorted(ver for doc, ver in indexed if doc == d.id and ver != d.version))
                for d in visible[offset:offset + 20]
            ]
        return execute("list_documents", page, lambda r: f"{len(r)} relevant documents")

    @function_tool(failure_error_function=None)
    def search_evidence(query: str) -> str:
        """Find relevant passages in the current authorized document versions."""
        return execute("search_evidence", lambda: search(query), lambda r: f"{len(r)} evidence passages")

    @function_tool(failure_error_function=None)
    def read_document(document: str, version: int, location: str, offset: int = 0) -> str:
        """Read an exact page, paragraph, line or row. Version zero is latest. Start at offset zero and follow next_offset."""
        return execute("read_document", lambda: read(document, version, location, offset),
                       lambda _: "1 evidence passage")

    @function_tool(failure_error_function=None)
    def compare_evidence(first_id: str, first_location: str, second_id: str, second_location: str) -> str:
        """Retrieve two current-version passages side by side for fact comparison."""
        return execute("compare_evidence", lambda: [read(first_id, 0, first_location),
                       read(second_id, 0, second_location)], lambda _: "2 evidence passages compared")

    @function_tool(failure_error_function=None)
    def calculate_exposure(total: str, disclosed: str, representation_limit: str) -> str:
        """Compute undisclosed exposure and excess above a representation limit in one currency."""
        return execute("calculate_exposure", lambda: math.exposure(total, disclosed, representation_limit))

    @function_tool(failure_error_function=None)
    def analyze_ownership(owners: list[str], first: list[str], second: list[str]) -> str:
        """Reconcile equally ordered names and percentage figures from two sources."""
        return execute("analyze_ownership", lambda: math.ownership(owners, first, second))

    @function_tool(failure_error_function=None)
    def build_timeline(dates: list[str], events: list[str]) -> str:
        """Sort ISO dates and equally ordered events chronologically."""
        return execute("build_timeline", lambda: [
            dict(date=day.isoformat(), event=label)
            for day, label in sorted((date.fromisoformat(d), e) for d, e in zip(dates, events, strict=True))
        ])

    @function_tool(failure_error_function=None)
    def build_entity_graph(entities: list[str]) -> str:
        """Retrieve evidence mentioning up to six candidate entities for relationship construction."""
        return execute("build_entity_graph", lambda: {name: search(name)[:2] for name in entities[:6]})

    @function_tool(failure_error_function=None)
    def check_readiness(satisfied: list[str], incomplete: list[str]) -> str:
        """Compute checklist points for proposed statuses. Cite supporting evidence in the final report."""
        def score():
            if set(satisfied) & set(incomplete) or (set(satisfied) | set(incomplete)) - math.WEIGHTS.keys():
                raise ValueError()
            points = {k: v if k in satisfied else v / 2 if k in incomplete else 0 for k, v in math.WEIGHTS.items()}
            return dict(points=points, score=sum(points.values()))
        return execute("check_readiness", score)

    @function_tool(failure_error_function=None)
    def simulate_scenario(kind: Literal["delay_days", "percentage", "approval_missing", "deadline_missed"],
                          baseline: str, change: str) -> str:
        """Compute date or percentage changes or flag a missing approval or missed deadline."""
        return execute("simulate_scenario", lambda: math.scenario(kind, baseline, change))

    @function_tool(failure_error_function=None)
    def find_counterevidence(alternative_terms: str) -> str:
        """Search the evidence for exceptions, alternative explanations or opposing terms."""
        return execute("find_counterevidence", lambda: search(alternative_terms),
                       lambda r: f"{len(r)} potential counterevidence passages")

    return [list_documents, search_evidence, read_document, compare_evidence, calculate_exposure, analyze_ownership,
            build_timeline, build_entity_graph, check_readiness, simulate_scenario, find_counterevidence]

