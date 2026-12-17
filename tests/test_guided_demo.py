from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src.agent import LiveAnswer
from src.documents import make_document, validate_citation
from src.guided_demo import CONSENT_FILE, CONSENT_TEXT, DEFAULT_QUESTION, DemoCase, citation, sources


def test_public_handoff_from_question_to_admin_resolution():
    case = DemoCase()
    case.ask("User", DEFAULT_QUESTION)
    answer = case.conversations["User"][-1][1]
    ticket, = case.tickets
    assert ticket.status == "Open"
    assert "Elisa Nobre" in answer.text and ticket.id in answer.text
    sections = {(d.id, d.version): d.sections for d in sources().values()}
    assert all(validate_citation(cite, sections) for cite in ticket.evidence)

    case.ask("User", "Whose signature is missing?")
    assert case.tickets == [ticket]
    case.ask("Admin", "Why was this sent to me?", ticket)
    assert DEFAULT_QUESTION in case.conversations["Admin"][-1][1].text
    with pytest.raises(ValueError, match="signed consent"):
        case.reply("Admin", ticket, "Close the request", "Resolve")
    case.reply("Admin", ticket, "Please send the consent.", "Request information")
    assert ticket.status == "Waiting for user"
    case.attach_consent(ticket)
    case.reply("User", ticket, "I attached the consent.", "Reply")
    assert ticket.status == "Open"
    case.ask("Admin", "Has the signature arrived?", ticket)
    renewed = case.conversations["Admin"][-1][1]
    assert "still needs to review" in renewed.text
    signed = make_document(CONSENT_FILE, CONSENT_FILE, 1, CONSENT_TEXT.encode())
    assert validate_citation(renewed.evidence[1], {(signed.id, signed.version): signed.sections})
    case.reply("Admin", ticket, "I verified the signature.", "Resolve")
    assert ticket.status == "Resolved"
    assert ticket.messages[-1] == ("Admin", "I verified the signature.")
    case.ask("User", DEFAULT_QUESTION)
    final = case.conversations["User"][-1][1].text
    assert "marked the signature case resolved" in final
    assert "regulatory review remains open" in final
    assert case.tickets == [ticket]


def test_supported_questions_and_out_of_scope_escalation():
    case = DemoCase()
    for question, expected in [
        ("How much are we paying?", "USD 18 million"),
        ("What is the tax exposure?", "BRL 900,000"),
        ("What is the deadline?", "31 August 2026"),
        ("Who owns the shares?", "ownership percentages"),
    ]:
        case.ask("User", question)
        assert expected in case.conversations["User"][-1][1].text
    assert case.tickets == []
    case.ask("User", "What should our logo look like?")
    ticket, = case.tickets
    assert ticket.topic == "manual" and ticket.status == "Open"
    assert DemoCase().tickets == []


def test_role_toggle_and_handoff_controls_share_a_browser_session(monkeypatch):
    monkeypatch.setenv("ENABLE_LIVE_AI", "false")
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()

    def click(label):
        next(button for button in app.button if button.label == label).click().run()
        assert not app.exception

    def switch_role(name):
        next(group for group in app.get("button_group") if group.key == "guided-role").set_value(name).run()
        assert not app.exception

    click("Explore Interactive Demo")
    click(DEFAULT_QUESTION)
    switch_role("Admin")
    click("Request information")
    assert app.session_state["guided-case"].tickets[0].status == "Waiting for user"
    switch_role("User")
    click("Send example signed consent")
    switch_role("Admin")
    click("Resolve and notify user")
    switch_role("User")
    assert app.session_state["guided-case"].tickets[0].status == "Resolved"
    assert any("Resolved" in str(item.value) for item in app.markdown)


def test_local_live_answer_can_open_a_case_in_the_same_interface(monkeypatch):
    monkeypatch.setenv("ENABLE_LIVE_AI", "true")
    monkeypatch.setenv("OPENAI_API_KEY", "test-placeholder")
    get_option = st.get_option
    monkeypatch.setattr(st, "get_option", lambda key: "127.0.0.1" if key == "server.address" else get_option(key))
    calls = []

    def mock_live(settings, quota, docs, question, context, callback):
        calls.append(context["demo_role"])
        return LiveAnswer(
            text="Check Elisa Nobre’s unsigned consent with a reviewer.", review_topic="signature",
            evidence=[citation("Due_Diligence_Correspondence.docx", "Elisa Nobre's signed approval remains outstanding.")],
        ), [], {"total": 120}

    monkeypatch.setattr("src.guided_ui.investigate", mock_live)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
    next(button for button in app.button if button.label == "Explore Interactive Demo").click().run()
    assert app.toggle(key="guided-live").value
    next(button for button in app.button if button.label == DEFAULT_QUESTION).click().run()
    assert not app.exception
    assert app.session_state["guided-case"].tickets[0].topic == "signature"
    next(group for group in app.get("button_group") if group.key == "guided-role").set_value("Admin").run()
    next(button for button in app.button if button.label == "Why was this sent to me?").click().run()
    assert not app.exception
    assert calls == ["User", "Admin"]
    assert len(app.session_state["guided-case"].tickets) == 1

