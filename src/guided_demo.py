"""Session-local workflow for the fictional Project Atlas handoff."""
import re
from dataclasses import dataclass, field
from functools import lru_cache

from .demo import demo_docs
from .documents import make_document, normalized
from .intelligence import exposure
from .schemas import Citation

CONSENT_FILE = "Elisa_Nobre_Signed_Consent.txt"
CONSENT_TEXT = (
    "Sample record — for demonstration only.\n"
    "Project Atlas — Shareholder consent, 26 June 2026.\n"
    "I, Elisa Nobre, consent to the proposed sale of 80% of Canopy Circuit Tecnologia to "
    "Alder Meridian Capital under the Share Purchase Agreement.\n"
    "Signed: Elisa Nobre.\n"
)
DEFAULT_QUESTION = "Can we finish buying the business?"
PROMPTS = {
    "User": (DEFAULT_QUESTION, "Whose signature is missing?", "How much are we paying?"),
    "Admin": ("Why was this sent to me?", "Which document should I check?", "Has the signature arrived?"),
}


@dataclass
class Answer:
    text: str
    steps: list[str]
    evidence: list[Citation] = field(default_factory=list)
    handoff: str | None = None
    live: bool = False


@dataclass
class Ticket:
    id: str
    topic: str
    question: str
    reason: str
    evidence: list[Citation]
    status: str = "Open"
    messages: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class DemoCase:
    consent: bool = False
    tickets: list[Ticket] = field(default_factory=list)
    conversations: dict = field(default_factory=lambda: {"User": [], "Admin": []})

    def ask(self, role, question, ticket=None):
        question = question.strip()[:600]
        if not question:
            return
        answer = investigate(question, self, role, ticket)
        self.record(role, question, answer)

    def record(self, role, question, answer):
        if role == "User" and answer.handoff:
            handoff = next((item for item in self.tickets if item.topic == answer.handoff
                            and item.status != "Resolved"), None)
            if handoff:
                if handoff.question != question and ("User", question) not in handoff.messages:
                    handoff.messages.append(("User", question))
                answer.text += f" I added this to the existing admin case {handoff.id}."
            else:
                handoff = Ticket(f"ATLAS-{len(self.tickets) + 1:02}", answer.handoff, question,
                                 answer.text, answer.evidence)
                self.tickets.append(handoff)
                answer.text += f" I sent case {handoff.id} to the admin."
            answer.steps.append(f"Updated the admin queue for {handoff.id}.")
        self.conversations[role].append((question, answer))

    def attach_consent(self, ticket):
        if ticket.topic != "signature" or ticket.status == "Resolved" or self.consent:
            return
        self.consent = True
        ticket.status = "Open"
        ticket.messages.append(("User", f"Sent {CONSENT_FILE} for review."))

    def reply(self, role, ticket, text, action):
        text = text.strip()[:800]
        if ticket.status == "Resolved" or not text:
            return
        if role == "Admin" and action == "Resolve" and ticket.topic == "signature" and not self.consent:
            raise ValueError("Wait for the signed consent before resolving this case.")
        if role == "Admin" and action == "Resolve":
            ticket.status = "Resolved"
        elif role == "Admin" and action == "Request information":
            ticket.status = "Waiting for user"
        elif role == "User":
            ticket.status = "Open"
        ticket.messages.append((role, text))


@lru_cache(maxsize=1)
def sources():
    return {doc.name: doc for doc in demo_docs("atlas")}


def citation(filename, excerpt):
    doc = sources()[filename] if filename != CONSENT_FILE else make_document(
        CONSENT_FILE, CONSENT_FILE, 1, CONSENT_TEXT.encode()
    )
    quote = normalized(excerpt)
    location = next(location for location, passage in doc.sections.items() if quote in normalized(passage))
    return Citation(document=doc.id, version=doc.version, location=location, quote=quote)


def investigate(question, case, role, ticket=None):
    query = question.casefold()
    signature = "shareholder approval"
    if role == "Admin" and re.search(r"why|sent to|escalat|queue|hand.?off", query):
        if ticket:
            return Answer(f"The user asked: {ticket.question}\n\n{ticket.reason} Current status: {ticket.status}.",
                          [f"Read the handoff and status for {ticket.id}."], ticket.evidence)
        return Answer("There are no open questions to review yet. Switch to User and ask whether the deal can finish.",
                      ["Checked the admin queue."])

    if role == "Admin" and ticket and ticket.topic == "manual" and "document" in query:
        return Answer("The assistant did not find a source for this handoff. Ask the user for the document or detail "
                      "they want reviewed.", [f"Checked the evidence attached to {ticket.id}."])
    tax = re.search(r"\b(tax\w*|liabilit\w*|disclos\w*|brl)\b", query)
    timing = re.search(r"\b(when|deadlines?|dates?|june|august)\b", query)
    price = re.search(r"\b(cost\w*|price\w*|pay\w*|million|usd|worth)\b|how much", query)
    closing = re.search(r"\b(clos\w*|finish\w*|ready|complet\w*|proceed\w*|block\w*|missing|sign\w*|"
                        r"consent\w*|approv\w*|documents?)\b|go ahead", query)
    if closing and not (tax or timing or price):
        agreement = citation("Share_Purchase_Agreement.pdf", "Deliver executed consent from every required holder")
        correspondence = citation("Due_Diligence_Correspondence.docx", "Elisa Nobre's signed approval remains outstanding.")
        regulatory = citation("Due_Diligence_Correspondence.docx", "The regulatory review is incomplete.")
        steps = ["Read the sale agreement for the conditions that must be met.",
                 "Checked the deal team's correspondence for missing approvals."]
        if case.consent:
            signed = citation(CONSENT_FILE, "Signed: Elisa Nobre.")
            reviewed = any(t.topic == "signature" and t.status == "Resolved" for t in case.tickets)
            state = "The admin marked the signature case resolved." if reviewed else "The admin still needs to review it."
            return Answer(f"Elisa Nobre’s signed consent has arrived. {state} The regulatory review "
                          "remains open, so the file does not establish that the purchase can finish.",
                          steps + ["Read the signed consent and checked the review status."],
                          [agreement, signed, regulatory])
        return Answer(f"We’re still waiting for one {signature}: Elisa Nobre’s signed consent. "
                      "The agreement requires it, and the regulatory review is still open. "
                      "Ask the deal team to send Elisa’s signature.",
                      steps, [agreement, correspondence, regulatory], "signature")
    if tax:
        finance = citation("Financial_Disclosure_Report.pdf", "Previously disclosed tax exposure is BRL 300,000")
        assessment = citation("Tax_Assessment_Notice.pdf", "Total unresolved tax exposure is BRL 1,200,000.")
        threshold = citation("Share_Purchase_Agreement.pdf", "Undisclosed tax liabilities do not exceed BRL 500,000")
        amounts = exposure(1200000, 300000, 500000)
        return Answer(f"The tax notice lists BRL 1.2 million, including the BRL 300,000 already disclosed. "
                      f"That leaves BRL {int(amounts['undisclosed']):,} undisclosed, which is "
                      f"BRL {int(amounts['excess']):,} above the agreement’s stated limit. "
                      "The discrepancy is documented. Any legal consequences need review.",
                      ["Compared the financial disclosure with the tax assessment.",
                       "Calculated the gap and compared it with the agreement."], [finance, assessment, threshold])
    if price:
        price = citation("Share_Purchase_Agreement.pdf", "purchase price is USD 18,000,000")
        return Answer("The agreement lists a base price of USD 18 million for 80% of the business. "
                      "The price is subject to adjustment.", ["Read the consideration clause."], [price])
    if timing:
        date = citation("Share_Purchase_Agreement.pdf", "Target closing is 30 June 2026. The outside date is 31 August 2026.")
        return Answer("The target closing date is 30 June 2026. The agreement lists an outside date of 31 August 2026 "
                      "and calls for a written agreement for extensions.", ["Read the agreement’s timing clause."], [date])
    if re.search(r"\b(own\w*|share\w*|stake\w*|seller\w*|buyer\w*|percent\w*)\b", query):
        contract = citation("Share_Purchase_Agreement.pdf", "will acquire 80% of Canopy Circuit Tecnologia")
        holders = citation("Shareholder_Agreement.pdf", "Marina Vale holds 60%; Tomas Rios holds 25%; Elisa Nobre holds 15%.")
        registry = citation("Corporate_Ownership_Register.csv", "Tomas Rios | 20")
        return Answer("The buyer would acquire 80%. Two records disagree on the existing ownership percentages, "
                      "so the current split needs a verified shareholder register.", ["Compared the sale agreement, "
                      "shareholder agreement and ownership register."], [contract, holders, registry])
    return Answer("I couldn’t find an answer in the case files. A reviewer can ask for more information.",
                  ["Checked the question against the topics covered by the demo evidence."], handoff="manual")

