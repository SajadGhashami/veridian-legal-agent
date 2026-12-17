from typing import Literal

from pydantic import BaseModel, ConfigDict


class Structured(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Citation(Structured):
    document: str
    version: int
    location: str
    quote: str


class Finding(Structured):
    key: str
    title: str
    description: str
    category: str
    severity: Literal["Critical", "High", "Medium", "Low", "Informational"]
    evidence_status: Literal["Documented", "Inferred", "Disputed", "Insufficient Evidence", "Hypothetical"]
    evidence: list[Citation]
    counterevidence: list[Citation]
    action: str
    lawyer_review: bool


class Relationship(Structured):
    source: str
    target: str
    relationship: str
    status: Literal["Documented", "Inferred"]
    evidence: list[Citation]


class Challenge(Structured):
    finding_key: str
    original: str
    supporting: list[Citation]
    counterevidence: list[Citation]
    interpretation: str
    revised: str
    required: str


class ReadinessItem(Structured):
    category: str
    status: Literal["Satisfied", "Incomplete", "Unresolved"]
    reason: str
    evidence: list[Citation]


class Investigation(Structured):
    summary: str
    findings: list[Finding]
    financial: list[str]
    contradictions: list[str]
    outstanding: list[str]
    actions: list[str]
    limitations: list[str]
    relationships: list[Relationship]
    challenges: list[Challenge]
    readiness: list[ReadinessItem]
    resolved_keys: list[str]

