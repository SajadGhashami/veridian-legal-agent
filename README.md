# Veridian Legal Intelligence

**Discover what others overlook.**

Can a purchase close if a signature is missing? Project Atlas follows an offer of USD 18 million for 80% of a software company. Read the case files, check the source behind an answer, and switch to Admin to see what the reviewer receives.

## Try it

Use Python 3.13 and run from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On Bash, use `.venv/bin/python` in place of the Windows path. Open [the local app](http://localhost:8501) and choose **Explore Interactive Demo**.

1. In **User**, ask **Can we finish buying the business?** The assistant finds a missing signature and opens a handoff.
2. Switch to **Admin**, ask why it was sent, and click **Request information**.
3. Switch to **User** and send the example signed consent. Return to **Admin** to review it and **Resolve and notify user**.
4. Switch back to **User** to see the decision. The signature request can close while a separate regulatory review remains open.

The two roles share the current browser session. The guided demo uses predefined checks and needs no key. Open **Recorded investigations** to compare the original findings with what changed after a new document arrived.

![Veridian role-switching demo](docs/screenshots/interactive-demo.png)

## Use live AI in the same demo

Copy [the example settings](.streamlit/secrets.example.toml) to `.streamlit/secrets.toml`. Set `ENABLE_LIVE_AI = true` and fill in `OPENAI_API_KEY` in that ignored file. Optionally set `OPENAI_MODEL`. Then launch the same app on the loopback address:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open [the local app](http://127.0.0.1:8501) and select **Explore Interactive Demo**. **Use live AI** appears above the conversation. Try **“Compare the two ownership records and tell me which percentages conflict.”** The model chooses tools, examines what they return and either answers with exact sources or creates a handoff. Open the tool panel under an answer to see what ran. Both roles can ask live questions. Turn the toggle off to use the predefined evidence checks in the same session.

Live questions go to OpenAI and use your API credits. The local process enforces a shared daily request limit, turn and tool limits, a time limit and a token budget. Keep the live launch bound to loopback and use the sample records.

## What's inside

- **Matters** introduces each example in plain English. Project Atlas follows a business purchase with conflicting ownership records and a missing signature. Project Heritage follows a family's plan for passing on property when two records value the same warehouse differently.
- **AI Agent** runs the interactive handoff and shows the recorded investigations, evidence, relationship map and what-if scenarios.
- **Documents** shows the whole selected file. Spreadsheets appear as tables, and the original file is available to download. Use **Find text in this project** if you need to search across files.
- **History and Reports** shows a short summary and key findings, with PDF and Word downloads. The **Case timeline** shows dated milestones, and the **Relationship map** shows how the parties are connected. Choose **Original** or **Updated** to see the corresponding evidence.

```mermaid
flowchart LR
    Q[Question in User or Admin view] --> W[Shared conversation]
    W --> G[Guided evidence checks]
    W --> L[Optional local OpenAI agent]
    G --> S[Project Atlas case files]
    L --> T[Scoped Python tools]
    T --> S
    L --> V[Exact citation validation]
    G --> A[Answer or handoff]
    V --> A
    A --> R[Admin review and reply]
    R --> W
```

The live agent can list and read documents, search passages, compare records, calculate exposure, reconcile ownership, build timelines, test scenarios and look for contrary evidence. It examines only the Project Atlas records and the example consent form when you send it to Admin. The recorded examples and test-only expected findings stay outside the live prompt. The readiness score in recorded reports describes how complete the documented evidence is.

### Engineering details

- **Agent orchestration and function calling.** The OpenAI Agents SDK runs a tool loop through the Responses API. The model chooses a tool and can call another one after inspecting the result. Python tools handle operations such as ownership reconciliation.
- **Agentic RAG.** The agent decides when to retrieve evidence. Keyword search ranks matching passages, and a read tool can return an exact page, paragraph, or row. The model can use those tool results when answering.
- **Context engineering.** The app supplies up to four recent exchanges for the current role, recent handoffs, and whether the consent form has arrived. Follow-up questions can use this state within the browser session.
- **Structured outputs and grounding.** Pydantic defines the answer, evidence, and review status. The server checks cited versions, locations, and quotes. Matching the quote establishes what the source says. Assessing whether it supports the conclusion still takes review.
- **Human-in-the-loop review.** The app can open a handoff from the response’s review status. The Admin can request evidence and record a decision.
- **Guardrails, observability, and evaluation.** Live runs have tool, turn, time, and token limits. The chat shows tool outcomes and reported token use. The offline evaluation calculates finding precision, recall, and citation accuracy on the saved cases.

## Run the checks

```shell
python -m pytest
python scripts/evaluate_recordings.py
```

Offline tests cover the role switch and complete handoff, scope and quota checks, mocked agent tool dispatch, citation validation, document updates and exports. The evaluation script checks the saved examples against expected findings. To opt into the paid smoke test, set `VERIDIAN_RUN_PAID_TEST=1` and `OPENAI_API_KEY` in the process environment, then run `python -m pytest -k optional_paid`.

## Publish the portfolio page

After pushing the repository to GitHub, open **Settings → Pages**. Choose **Deploy from a branch**, select **main** and **/docs**, then save. [docs/index.md](docs/index.md) is the landing page. It uses the repository’s GitHub URL for the source and setup links. [GitHub Pages publishing guide](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

To give visitors an app they can click through, deploy the repository to Streamlit Community Cloud. Select `main`, set the entry point to `app.py`, and choose Python 3.13 in Advanced settings. Leave the live settings unset for the public guided demo. When it’s deployed, add `demo_url: https://your-app.streamlit.app` to the front matter in [docs/index.md](docs/index.md) using your real app URL. GitHub Pages serves the portfolio page and Streamlit runs the Python app. [Streamlit deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

The project uses sample records for demonstration. The role switch, conversation, and handoffs stay in your current browser session. See [SECURITY.md](SECURITY.md) for operating boundaries. [PyMuPDF licensing](https://pymupdf.io/licensing)

