import asyncio
import io
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pytest
from docx import Document as Word
from streamlit.testing.v1 import AppTest

from src.agent import DailyQuota, LiveAnswer, investigate, run_sdk
from src.config import DEFAULT_LIMITS, config
from src.demo import CASES, case_timeline, demo_docs, recorded
from src.documents import extract, make_document, verify
from src.intelligence import change_scope, exposure, ownership, readiness, scenario, snapshot
from src.reports import export
from src.schemas import Citation
from src.tools import register


def test_public_has_no_accounts_or_api_calls(monkeypatch):
    monkeypatch.setenv("ENABLE_LIVE_AI", "true")
    monkeypatch.setenv("OPENAI_API_KEY", "test-placeholder")
    settings = config(address="0.0.0.0")
    assert not settings.live and not settings.key
    quota = DailyQuota()
    with pytest.raises(PermissionError):
        investigate(settings, quota, [], "Review", {}, runner=lambda *_: pytest.fail("Provider reached"))
    assert quota.count == 0
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
    assert not app.exception
    assert any("Interactive Demo" in widget.label for widget in app.button)
    assert not any("Sign In" == widget.label for widget in app.button)


def test_atomic_quota():
    quota = DailyQuota()

    def reserve(_):
        try:
            quota.reserve(3)
        except ValueError:
            return False
        return True

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(reserve, range(12))) == 3


def test_documents_and_reports():
    docs = demo_docs("atlas")
    assert {d.name.rsplit(".", 1)[1] for d in docs} == {"pdf", "docx", "csv"}
    assert all(d.sections for d in docs)
    assert extract("test.txt", b"title\nreference")["Line 2"] == "reference"
    with pytest.raises(ValueError):
        extract("spoof.pdf", b"Hello")
    with pytest.raises(ValueError):
        extract("binary.txt", b"zero\x00")
    _, result = recorded("atlas")
    pdf = export("pdf", "Project Atlas", result)
    assert "Project Atlas" in extract("briefing.pdf", pdf)["Page 1"]
    word = Word(io.BytesIO(export("docx", "Project Atlas", result)))
    assert any("Risk register" in p.text for p in word.paragraphs)


def test_calculations_and_readiness():
    assert exposure(1200000, 300000, 500000)["excess"] == "400000"
    assert exposure(450000, 300000, 500000)["undisclosed"] == "150000"
    assert ownership(["A", "B"], [55, 45], [50, 50])["owners"][0]["delta_points"] == "-5"
    assert scenario("delay_days", "2026-06-30", "90")["hypothetical"] == "2026-09-28"
    assert scenario("percentage", "18000000", "-10")["difference"] == "-1800000.00"
    assert readiness(recorded("atlas")[1].readiness)[0] == 55
    assert readiness([])[0] == 0


def test_report_timeline_uses_dated_case_sources():
    for case in CASES:
        original = case_timeline(case)
        updated = case_timeline(case, updated=True)
        assert [item for item in updated if item[2] != "New evidence"] == original
        assert len(updated) == len(original) + 1
        for changes in (False, True):
            documents = {doc.name: doc for doc in demo_docs(case, updated=changes, history=True)}
            milestones = case_timeline(case, updated=changes)
            assert milestones == sorted(milestones)
            for day, _, _, source, _ in milestones:
                value = date.fromisoformat(day)
                text = " ".join(documents[source].sections.values())
                assert day in text or f"{value.day} {value:%B %Y}" in text


def test_bootstrapped_recordings_validate_citations_and_track_updates():
    for case, key in [("atlas", "tax"), ("heritage", "warehouse")]:
        _, original = recorded(case)
        data, updated = recorded(case, True)
        docs = demo_docs(case, True, True)
        plan = change_scope(snapshot(demo_docs(case)), demo_docs(case, True), original)
        assert key in plan["affected"]
        assert "ownership" not in plan["affected"]
        assert data["changes"]["Unaffected findings"]
        sections = {(d.id, d.version): d.sections for d in docs}
        item = updated.findings[0]
        citation = item.evidence[0].model_copy(update={"quote": "Nonexistent fabricated quote"})
        broken = item.model_copy(update={"evidence": [citation]})
        others = [f for f in updated.findings if f.key != item.key]
        with pytest.raises(ValueError, match="unverified evidence"):
            verify(updated.model_copy(update={"findings": [broken, *others]}), sections)


def test_live_answer_is_checked_against_fictional_sources(monkeypatch):
    monkeypatch.setenv("ENABLE_LIVE_AI", "true")
    monkeypatch.setenv("OPENAI_API_KEY", "test-placeholder")
    settings = config(address="127.0.0.1")
    document = make_document("agreement", "Agreement.txt", 1, b"The stated purchase price is USD 100.")
    cite = Citation(document="agreement", version=1, location="Line 1",
                    quote="The stated purchase price is USD 100.")
    quota = DailyQuota()

    async def valid(*args):
        return LiveAnswer(text="USD 100", evidence=[cite], review_topic="none")

    async def invented(*args):
        return LiveAnswer(text="USD 500", evidence=[cite.model_copy(update={"document": "outside"})], review_topic="none")

    result, _, _ = investigate(settings, quota, [document], "What is the price?", {}, runner=valid)
    assert result.text == "USD 100"
    with pytest.raises(ValueError, match="could not be verified"):
        investigate(settings, quota, [document], "What is the price?", {}, runner=invented)
    assert quota.count == 2


def test_sdk_dispatches_model_tool_request_without_paid_call(monkeypatch):
    from agents import ModelResponse, Usage
    from agents.models.openai_responses import OpenAIResponsesModel
    from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage, ResponseOutputText

    monkeypatch.setenv("OPENAI_API_KEY", "test-placeholder")
    monkeypatch.setenv("ENABLE_LIVE_AI", "true")
    doc = make_document("a", "Agreement.txt", 1, b"The stated purchase price is USD 100.")
    answer = LiveAnswer(text="USD 100", review_topic="none", evidence=[
        Citation(document="a", version=1, location="Line 1", quote="The stated purchase price is USD 100.")])
    calls = []
    events = []
    tools = register([doc], 4, lambda _: None, events)

    async def fake_response(self, system, inputs, settings, tools, schema, *args, **kwargs):
        calls.append(settings)
        if len(calls) == 1:
            output = ResponseFunctionToolCall(id="fc_test", call_id="call_test", name="search_evidence",
                                              arguments='{"query":"purchase"}', type="function_call")
        else:
            assert "The stated purchase price" in json.dumps(inputs, default=str)
            output = ResponseOutputMessage(id="msg_test", type="message", status="completed", role="assistant",
                content=[ResponseOutputText(text=answer.model_dump_json(), annotations=[], type="output_text")])
        return ModelResponse(output=[output], usage=Usage(input_tokens=70, output_tokens=30, total_tokens=100),
                             response_id=f"resp_test_{len(calls)}")

    monkeypatch.setattr(OpenAIResponsesModel, "get_response", fake_response)
    usage = dict(input=0, output=0, total=0)
    settings = config(address="127.0.0.1")
    actual = asyncio.run(run_sdk(settings, "What is the price?", tools, DEFAULT_LIMITS, usage, lambda _: None, {}))
    assert actual == answer
    assert usage["total"] == 200 and calls[0].store is False
    assert [item["tool"] for item in events] == ["search_evidence"]


@pytest.mark.skipif(os.environ.get("VERIDIAN_RUN_PAID_TEST") != "1", reason="Explicit paid test opt-in required")
def test_optional_paid_atlas_run(monkeypatch):
    monkeypatch.setenv("ENABLE_LIVE_AI", "true")
    settings = config(address="127.0.0.1")
    assert settings.key, "Set OPENAI_API_KEY in the process environment before opting into this test."
    result, events, usage = investigate(settings, DailyQuota(), demo_docs("atlas"),
        "What was the agreed purchase price? Provide the exact source passage.", {})
    assert result.evidence
    assert usage["total"] > 0
    assert events and re.search(r"18[, ]?000[, ]?000|18 million", result.text, flags=re.IGNORECASE)

