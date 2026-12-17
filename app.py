import base64

import streamlit as st

st.set_page_config(page_title="Veridian Legal Intelligence", page_icon="assets/logo.svg", layout="wide")

try:
    import pandas as pd

    from src.config import ROOT
    from src.demo import CASES, case_timeline, demo_docs, recorded
    from src.guided_ui import render_demo
    from src.intelligence import scenario
    from src.ui import activity, document_view, graph, report_preview, result_view, timeline_chart
except ImportError:
    st.error("This Python environment is missing a Veridian dependency.")
    st.caption("Install the project requirements with the same Python interpreter you use to start Streamlit.")
    st.code("python -m pip install -r requirements.txt\npython -m streamlit run app.py", language="shell")
    st.stop()

st.html(ROOT / "assets" / "style.css")
st.logo(str(ROOT / "assets" / "logo.svg"), size="medium")

DISCLAIMER = "Sample cases and documents for demonstration."


def public_matter(label="Choose a case"):
    return st.selectbox(label, list(CASES), format_func=lambda key: CASES[key]["name"],
                        key=f"public-case-{label}", index=list(CASES).index(st.session_state.get("case", "atlas")))


def action(operation):
    try:
        return operation()
    except ValueError as error:
        st.warning(str(error))


def engineering_overview():
    st.subheader("AI engineering behind the live demo")
    st.markdown(
        "The app runs in **Python** and **Streamlit**. The **OpenAI Agents SDK** handles the tool loop through the "
        "**Responses API**. **Pydantic** checks the shape of the answer before the app displays it."
    )
    topics = [
        (":material/build:", "Agent Orchestration & Function Calling",
         "Ask who owns the company and the model can pull up both ownership records, then call a Python tool "
         "to calculate the difference."),
        (":material/search:", "Agentic RAG",
         "The model chooses when to search. Keyword matches point it to the right documents, and it can read "
         "the exact page, paragraph, or row before citing it."),
        (":material/forum:", "Context Engineering",
         "A follow-up gets up to four recent exchanges from the current role, the latest handoff statuses, "
         "and whether the signature has arrived. Tools add document excerpts as needed."),
        (":material/data_object:", "Structured Outputs",
         "The response has separate fields for the answer, citations, and the kind of review needed. "
         "The app reads the review field to decide whether to open a case."),
        (":material/fact_check:", "Grounding & Hallucination Mitigation",
         "The server checks that each quote appears in the cited file, version, and location. It rejects "
         "invalid citations and direct answers without a source."),
        (":material/person_check:", "Human-in-the-Loop Review",
         "When a signature is missing, the Admin can request a copy, check what comes in, and decide "
         "whether to close the request."),
    ]
    for start in range(0, len(topics), 3):
        for column, (icon, title, detail) in zip(st.columns(3), topics[start:start + 3]):
            with column, st.container(border=True, height="stretch"):
                st.markdown(f"{icon} **{title}**")
                st.write(detail)
    st.markdown(
        "**Runtime guardrails** cap tool calls, model turns, time, and token use. "
        "Document tools are scoped to the Project Atlas files.\n\n"
        "**Observability** comes from the tool panel, which shows what ran and how many tokens OpenAI reported. "
        "**Offline evaluation** measures precision, recall, and citation accuracy on the saved cases."
    )
    st.caption(
        "PyMuPDF and python-docx read the source files. Pandas displays evidence tables. "
        "NetworkX and Plotly draw the relationship map. ReportLab and python-docx export reports."
    )


def overview():
    logo = base64.b64encode((ROOT / "assets" / "logo.svg").read_bytes()).decode()
    st.html(f"""
      <div class="v-brand"><img src="data:image/svg+xml;base64,{logo}" alt="">
        <div><div class="v-wordmark">Veridian Legal Intelligence</div>
        <div class="v-tag">Discover what others overlook.</div></div>
      </div>
      <section class="v-hero"><div><div class="v-eyebrow">Interactive portfolio demo</div>
        <h1>Intelligence beyond <em>legal research.</em></h1>
        <p>Can the deal close if a shareholder still needs to sign? Look through the case files and send the issue to a reviewer.
        The guided demo needs no API key. Enable OpenAI locally to see the live agent decide what to check.</p>
      </div><aside class="v-brief" aria-label="Featured case study">
        <div class="v-eyebrow">Interactive demo</div><h2>Project Atlas</h2>
        <p>An investor offers USD 18 million for 80% of a software company.</p>
        <dl><div><dt>Target closing date</dt><dd>30 June 2026</dd></div>
        <div><dt>Missing approval</dt><dd>Elisa Nobre’s signed consent</dd></div>
        <div><dt>Where to look</dt><dd>The agreement and deal emails</dd></div></dl>
      </aside></section>""")
    with st.container(horizontal=True):
        if st.button("Explore Interactive Demo", type="primary", icon=":material/arrow_forward:"):
            st.session_state["case"] = "atlas"
            st.session_state["agent-workspace"] = "Interactive demo"
            st.switch_page(pages["agent"])
        if st.button("View Sample Intelligence Report", icon=":material/description:"):
            st.switch_page(pages["history"])
    st.caption(DISCLAIMER)
    engineering_overview()
    st.subheader("Follow Project Atlas in this order")
    st.markdown(
        "1. **Overview** — Start here to see what Veridian does and how to try it.\n"
        "2. **Matters** — Read the story behind Project Atlas. A matter is a case that groups its files and findings.\n"
        "3. **Documents** — Open **Due Diligence Correspondence** to see whose signature is missing.\n"
        "4. **AI Agent** — Ask **“Can we finish buying the business?”** See what the assistant checked, then switch to **Admin** to review the request.\n"
        "5. **History and Reports** — Open the saved Atlas report to see the findings, sources, and what still needs checking."
    )
    with st.container(key="live-demo-setup"), st.expander("**How to enable the live demo**"):
        st.markdown(
            "The guided demo uses built-in checks. In the live demo, the OpenAI model chooses tools, "
            "reads their results, and answers with sources. Both use the Project Atlas case files."
        )
        st.markdown("On your own computer, add these settings to `.streamlit/secrets.toml` in the project folder:")
        st.code('OPENAI_API_KEY = "your-api-key"\nENABLE_LIVE_AI = true', language="toml")
        st.markdown("Then start Veridian locally from the project folder:")
        st.code(r".\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1", language="powershell")
        st.markdown(
            "Open **AI Agent → Interactive demo** and check that **Use live AI** is on. "
            "Live questions go to OpenAI and use API credits."
        )


CASE_GUIDES = {
    "atlas": {
        "description": "An investor offers USD 18 million for 80% of a software company. Elisa Nobre still needs to sign.",
        "audience": "For lawyers and deal teams checking whether a business purchase can go ahead.",
        "question": "What is missing before the buyer can finish the purchase?",
        "search": "signed approval",
        "update_hint": "See how a new tax document changes an earlier finding.",
    },
    "heritage": {
        "description": "A family is planning who will receive its businesses and property. "
                       "Two records put the same Porto warehouse at EUR 3.2 million and EUR 2.75 million.",
        "audience": "For families and the advisers who help them plan who will receive their property.",
        "question": "Which property value should the family check before making a decision?",
        "search": "Porto Warehouse",
        "update_hint": "See which property value gets corrected and what new problem appears.",
    },
}


def matters_page():
    st.title("Matters")
    st.write("A matter is one case or project. It keeps the documents, questions and reports for that case together.")
    st.caption("Choose a case below. Each one gives you a question to start with.")
    for key, case in CASES.items():
        guide = CASE_GUIDES[key]
        with st.container(border=True):
            st.subheader(case["name"])
            st.write(guide["description"])
            st.caption(guide["audience"])
            st.markdown(f"**Start with this question**  \n{guide['question']}")
            if st.button(f"See what the assistant found in {case['name']}", key=f"open-{key}"):
                st.session_state["case"] = key
                st.session_state["agent-workspace"] = "Recorded investigations"
                st.switch_page(pages["agent"])


def recorded_panel():
    case = public_matter("Choose a project")
    details = CASES[case]
    guide = CASE_GUIDES[case]
    st.subheader(details["name"])
    st.write(guide["description"])
    st.caption(guide["audience"])
    st.markdown(f"**Start with this question**  \n{guide['question']}")
    st.info("This is a saved example. Open Evidence to see the exact lines behind the answer.")
    updated = st.toggle("Show the updated document", key=f"public-update-{case}")
    st.caption(guide["update_hint"])
    data, result = recorded(case, updated)
    result_view(result, data["changes"])
    with st.expander("Recorded conversation and tool replay"):
        st.markdown("**Objective**")
        st.text(data["objective"])
        st.markdown("**Recorded response**")
        st.text(result.summary)
        step = st.slider("Replay through step", 1, len(data["events"]), 1)
        activity(data["events"][:step])
    with st.expander("Try a what-if scenario"):
        st.write("See what happens to the numbers or dates if a detail changes, such as a missed deadline.")
        scenario_panel(case)


def scenario_panel(case):
    choices = {
        "Closing delayed": ("delay_days", "2026-06-30", "90", "Date adjustment in days"),
        "Purchase price reduced": ("percentage", "18000000", "-10", "Percentage change"),
        "Tax exposure increased": ("percentage", "1200000", "25", "Percentage change"),
        "Shareholder approval missing": ("approval_missing", "Approval delivered", "", ""),
        "Contractual deadline missed": ("deadline_missed", "Obligation met on time", "", ""),
    }
    options = list(choices) if case == "atlas" else ["Contractual deadline missed", "Tax exposure increased"]
    picked = st.selectbox("Hypothetical change", options)
    kind, original, change, label = choices[picked]
    if case == "heritage" and label:
        original = "0"
    if label:
        original = st.text_input("Original date or amount", original, key=f"baseline-{picked}")
        change = st.text_input(label, change, key=f"change-{picked}")
    result = action(lambda: scenario(kind, original, change))
    if result:
        st.dataframe(pd.DataFrame([{k.title(): v for k, v in result.items() if k != "limitation"}]), hide_index=True)
        st.caption(result["limitation"])
        if case == "atlas" and kind == "delay_days":
            st.caption("The agreement gives 31 August 2026 as the outside date. Check what it says about written extensions.")


def agent_page():
    st.title("AI Agent")
    st.write("Ask a question about the documents and see which files support the answer. "
             "If something is missing, the assistant can ask a reviewer for help in the interactive demo.")
    st.caption("Choose Interactive demo to ask about buying a business, or Recorded investigations to explore either project.")
    options = ["Interactive demo", "Recorded investigations"]
    default = None if "agent-workspace" in st.session_state else options[0]
    workspace = st.segmented_control("Workspace", options, default=default, key="agent-workspace") or options[0]
    if workspace == "Interactive demo":
        render_demo()
    else:
        recorded_panel()


def search_results(hits):
    if not hits:
        st.caption("No matching passages.")
    for hit in hits:
        st.caption(f"{hit['document'].replace('_', ' ')} · {hit['location']}")
        st.text(hit["text"])


def documents_page():
    st.title("Documents")
    st.write("Choose a project and a file to read the full document or download the original.")
    case = public_matter("Project")
    docs = demo_docs(case, updated=True, history=True)
    document_view(docs, key=f"public-docs-{case}")
    with st.expander("Find text in this project"):
        term = st.text_input("Search documents", placeholder=CASE_GUIDES[case]["search"])
        query = term.strip().casefold()
        if query:
            search_results([dict(document=d.name, location=k, text=v)
                            for d in docs for k, v in d.sections.items() if query in v.casefold()][:20])


def history_page():
    st.title("History and Reports")
    st.write("Choose a saved report to read the findings or download a copy.")
    reports = [(case, updated) for case in CASES for updated in (False, True)]
    preferred = (st.session_state.get("case", "atlas"), False)
    case, updated = st.selectbox(
        "Saved report", reports, index=reports.index(preferred) if preferred in reports else 0,
        format_func=lambda option: f"{CASES[option[0]]['name']} · {'Updated' if option[1] else 'Original'}",
    )
    details = CASES[case]
    _, result = recorded(case, updated)
    report_preview(details["name"], result,
                   details={key: details[key] for key in ("area", "jurisdictions", "description")})
    st.subheader("Case timeline")
    timeline_chart(case_timeline(case, updated))
    st.subheader("Relationship map")
    st.caption("Hover over a point to see its connections, or choose a relationship to read its source.")
    graph(result)


pages = {
    "home": st.Page(overview, title="Overview", icon=":material/space_dashboard:", default=True),
    "matters": st.Page(matters_page, title="Matters", icon=":material/folder_open:", url_path="matters"),
    "agent": st.Page(agent_page, title="AI Agent", icon=":material/search:", url_path="investigate"),
    "docs": st.Page(documents_page, title="Documents", icon=":material/library_books:", url_path="documents"),
    "history": st.Page(history_page, title="History and Reports", icon=":material/description:", url_path="reports"),
}
st.navigation(list(pages.values())).run()
