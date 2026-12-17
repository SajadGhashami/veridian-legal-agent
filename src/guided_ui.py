import streamlit as st

from .agent import DailyQuota, LiveQuestionError, investigate
from .config import config
from .documents import make_document
from .guided_demo import CONSENT_FILE, CONSENT_TEXT, PROMPTS, Answer, DemoCase, sources
from .reports import cite_line

ROLE_STYLES = {
    "User": ("#122824", "#315146", "#ecf2eb", "#1e493b"),
    "Admin": ("#182a3f", "#354d68", "#eaf0f7", "#264c75"),
}


@st.cache_resource
def daily_quota():
    return DailyQuota()


def render_demo():
    role = st.segmented_control("Switch demo role", ["User", "Admin"], default="User", key="guided-role") or "User"
    surface, borders, tint, accent = ROLE_STYLES[role]
    st.html(f"""
      <style>
      [data-testid="stSidebar"] {{ background-color: {surface}; }}
      [data-testid="stSidebarNav"] a[aria-current="page"] {{ background-color: {borders}; }}
      .case-intro {{ background: {tint}; border-left: 4px solid {accent}; border-radius: 6px;
                     padding: 1.2rem 1.4rem; }}
      .case-intro h2 {{ font: 600 1.5rem Georgia, serif; color: {surface}; margin: 0 0 .4rem; padding: 0; }}
      .case-intro p {{ margin: 0; }}
      </style>""")
    if "guided-case" not in st.session_state:
        st.session_state["guided-case"] = DemoCase()
    case = st.session_state["guided-case"]
    if role == "User":
        intro = ("Can we finish buying the business?",
                 "You’re helping buy a small software company. Check what’s missing before the deal can finish.")
    else:
        intro = ("Review the purchase",
                 "Review cases the assistant sends you, ask for missing evidence, and send a decision back to the user.")
    st.html(f'<section class="case-intro"><h2>{intro[0]}</h2><p>{intro[1]}</p></section>')
    st.caption("Project Atlas is at the approval stage. Switch roles to see what the reviewer receives.")
    try:
        values = st.secrets.to_dict()
    except FileNotFoundError:
        values = {}
    try:
        settings = config(values, address=st.get_option("server.address"))
    except (TypeError, ValueError):
        st.warning("Check the live AI limits in your app settings.")
        settings = None
    live = bool(settings and settings.live and st.toggle("Use live AI", value=True, key="guided-live"))
    if live:
        st.caption("Live questions go to OpenAI and use API credits. Use the case files and keep client information out of the chat.")
    else:
        st.caption("Guided mode uses predefined evidence checks.")
    if role == "Admin":
        queue, chat = st.columns([1.1, 1], gap="large")
        with queue:
            ticket = ticket_panel(case, role)
        with chat:
            st.subheader("Ask the assistant")
            conversation(case, role, ticket, settings if live else None)
    else:
        chat, updates = st.columns([1.35, 1], gap="large")
        with chat:
            st.subheader("Ask the assistant")
            conversation(case, role, settings=settings if live else None)
        with updates:
            st.subheader("Updates from the admin")
            ticket_panel(case, role)


def conversation(case, role, ticket=None, settings=None):
    role_key = role.lower()
    for question, answer in case.conversations[role]:
        with st.chat_message(role, avatar=":material/person:" if role == "User" else ":material/fact_check:"):
            st.text(question)
        with st.chat_message("assistant", avatar=":material/search:"):
            if answer.live:
                st.caption("Live AI")
            st.text(answer.text)
            with st.expander("See what the assistant checked"):
                for step in answer.steps:
                    st.text(f"• {step}")
                show_evidence(answer.evidence)
    with st.container(horizontal=True):
        for index, prompt in enumerate(PROMPTS[role]):
            if st.button(prompt, key=f"guided-{role_key}-prompt-{index}"):
                if ask(case, role, prompt, ticket, settings):
                    st.rerun()
    question = st.chat_input("Ask about the purchase or a handoff", key=f"guided-question-{role_key}", max_chars=600)
    if question and ask(case, role, question, ticket, settings):
        st.rerun()


def ask(case, role, question, ticket, settings):
    if not settings:
        case.ask(role, question, ticket)
        return True
    docs = list(sources().values())
    if case.consent:
        docs.append(make_document(CONSENT_FILE, CONSENT_FILE, 1, CONSENT_TEXT.encode()))
    context = {
        "demo_role": role,
        "signed_consent_supplied": case.consent,
        "previous_turns": [{"question": q, "answer": a.text[:1400]} for q, a in case.conversations[role][-4:]],
        "handoffs": [{"id": item.id, "topic": item.topic, "status": item.status} for item in case.tickets[-5:]],
        "selected_handoff": {"question": ticket.question, "status": ticket.status, "reason": ticket.reason}
        if ticket else None,
    }
    with st.status("Checking the demo documents", expanded=True) as status:
        latest = st.empty()
        try:
            result, events, usage = investigate(
                settings, daily_quota(), docs, question, context,
                callback=lambda event: latest.text(f"{event['tool']} · {event['status']}"),
            )
        except LiveQuestionError as error:
            status.update(label="Live question stopped", state="error")
            st.warning(str(error))
            return False
        except Exception:
            status.update(label="Live question stopped", state="error")
            st.warning("The live request did not finish. Check your OpenAI configuration or try guided mode.")
            return False
    steps = [f"{item['tool']} · {item['status']} · {item['detail']}" for item in events]
    if usage["total"]:
        steps.append(f"OpenAI reported {usage['total']:,} tokens.")
    topic = {"none": None, "signature": "signature", "other": "manual"}[result.review_topic]
    case.record(role, question, Answer(result.text, steps, result.evidence, topic, live=True))
    return True


def show_evidence(citations):
    for cite in citations:
        st.text(cite_line(cite))


def ticket_panel(case, role):
    if role == "Admin":
        count = sum(ticket.status != "Resolved" for ticket in case.tickets)
        st.subheader("Handoff queue")
        st.caption(f"{count} open {'case' if count == 1 else 'cases'}")
    if not case.tickets:
        st.info("No cases yet. Switch to User and ask whether the purchase can finish." if role == "Admin"
                else "If the assistant needs a reviewer, the handoff and any replies will appear here.")
        return None
    by_id = {item.id: item for item in case.tickets}

    def ticket_label(identifier):
        item = by_id[identifier]
        return f"{item.id} · {item.status} · " + ("Missing signature" if item.topic == "signature"
                                                  else "Question for review")

    selected = st.selectbox(
        "Review case" if role == "Admin" else "Your cases",
        list(by_id), format_func=ticket_label,
        key=f"guided-ticket-{role.lower()}",
    )
    ticket = by_id[selected]
    with st.container(border=True):
        st.markdown(f"**{ticket.id} · {ticket.status}**")
        st.text(ticket.question)
        with st.expander("Why the assistant handed this over"):
            st.text(ticket.reason)
            show_evidence(ticket.evidence)
        for author, message in ticket.messages:
            st.markdown(f"**{author}**")
            st.text(message)
        if ticket.topic == "signature" and case.consent:
            with st.expander("Read the signed consent example"):
                st.text(CONSENT_TEXT)
                st.download_button("Download consent example", CONSENT_TEXT, file_name=CONSENT_FILE,
                                   mime="text/plain", on_click="ignore", key=f"guided-consent-{role}")
        if ticket.status == "Resolved":
            return ticket
        if role == "User" and ticket.topic == "signature" and not case.consent:
            if st.button("Send example signed consent", type="primary", key=f"guided-attach-{ticket.id}"):
                case.attach_consent(ticket)
                st.rerun()
        defaults = {"Request information": "Please send Elisa Nobre’s signed consent." if ticket.topic == "signature"
                    else "Please send any additional evidence you have.",
                    "Resolve": "I reviewed the signed consent. This signature request is resolved. The deal still "
                               "needs regulatory review." if ticket.topic == "signature" else ""}
        with st.form(f"guided-message-{role}-{ticket.id}", clear_on_submit=True):
            message = st.text_area("Message to the user" if role == "Admin" else "Message to the admin",
                                   max_chars=800)
            with st.container(horizontal=True):
                reply = st.form_submit_button("Send reply")
                request = role == "Admin" and st.form_submit_button("Request information")
                resolve = (role == "Admin" and (ticket.topic != "signature" or case.consent)
                           and st.form_submit_button("Resolve and notify user"))
            if reply or request or resolve:
                action = "Resolve" if resolve else "Request information" if request else "Reply"
                note = message.strip() or defaults.get(action, "")
                if note:
                    case.reply(role, ticket, note, action)
                    st.rerun()
                st.warning("Enter a message.")
    return ticket

