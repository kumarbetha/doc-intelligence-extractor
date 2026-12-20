"""Strict JSON output schemas for extracted financial and legal documents."""

from typing import Literal

from pydantic import BaseModel, Field

DocType = Literal["invoice", "contract", "financial_statement", "unknown"]


class PartyInfo(BaseModel):
    vendor: str = Field(..., description="Issuing vendor or counterparty name")
    customer: str = Field(..., description="Recipient or client organization")


class DateInfo(BaseModel):
    document_date: str | None = Field(None, description="ISO or raw document date")
    due_date: str | None = Field(None, description="Payment due or expiry date")


class AmountInfo(BaseModel):
    currency: str = Field("USD", description="3-letter currency code")
    subtotal: float | None = Field(None)
    tax: float | None = Field(None)
    total: float | None = Field(None)


class ExtractedDocument(BaseModel):
    document_id: str
    tenant_id: str
    access_role: str
    doc_type: DocType
    parties: PartyInfo
    dates: DateInfo
    amounts: AmountInfo
    payment_terms: str | None = None
    summary: str
    redacted_entities: dict[str, int] = Field(default_factory=dict)
