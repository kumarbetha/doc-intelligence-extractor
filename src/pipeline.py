"""Document classification, template-driven extraction, map-reduce summarization, and Q&A."""

from collections import Counter
import math
import re
from typing import Any

from src.pii import redact_pii
from src.schemas import AmountInfo, DateInfo, DocType, ExtractedDocument, PartyInfo


def classify_document(text: str) -> DocType:
    lower = text.lower()
    if any(k in lower for k in ("invoice #", "invoice number", "amount due", "bill to")):
        return "invoice"
    if any(k in lower for k in ("master services agreement", "effective date", "termination", "whereas")):
        return "contract"
    if any(k in lower for k in ("balance sheet", "income statement", "operating revenue", "ebitda")):
        return "financial_statement"
    return "unknown"


def _search(pattern: str, text: str) -> str | None:
    match = re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE)
    return match.group(1).strip() if match else None


def _to_float(raw: str | None) -> float | None:
    if not raw:
        return None
    cleaned = raw.replace(",", "").replace("$", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return None


def map_reduce_summarize(text: str, chunk_chars: int = 1200) -> str:
    """Summarize long documents in map-reduce style across fixed-size chunks."""
    chunks = [text[i : i + chunk_chars].strip() for i in range(0, len(text), chunk_chars) if text[i : i + chunk_chars].strip()]
    if not chunks:
        return ""
    mapped: list[str] = []
    for chunk in chunks:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", chunk) if len(s.strip()) > 15]
        if sentences:
            mapped.append(sentences[0])
    # Reduce stage: keep up to 3 concise lead facts
    return " ".join(mapped[:3])


def extract_structured_fields(
    document_id: str,
    raw_text: str,
    tenant_id: str,
    access_role: str = "analyst",
    enable_pii_redaction: bool = True,
) -> ExtractedDocument:
    """Extract strict JSON fields after optional PII redaction."""
    if enable_pii_redaction:
        text, redacted = redact_pii(raw_text)
    else:
        text, redacted = raw_text, {}

    doc_type = classify_document(text)
    vendor = _search(r"^(?:Vendor|Provider|Supplier|Company):\s*(.+)$", text) or "Unknown Vendor"
    customer = _search(r"^(?:Bill To|Customer|Client):\s*(.+)$", text) or "Unknown Customer"
    doc_date = _search(r"^(?:Date|Invoice Date|Effective Date):\s*([0-9]{4}-[0-9]{2}-[0-9]{2})$", text)
    due_date = _search(r"^(?:Due Date|Expiration Date):\s*([0-9]{4}-[0-9]{2}-[0-9]{2})$", text)
    subtotal = _to_float(_search(r"^Subtotal:\s*\$?([0-9,]+\.?[0-9]*)$", text))
    tax = _to_float(_search(r"^Tax:\s*\$?([0-9,]+\.?[0-9]*)$", text))
    total = _to_float(_search(r"^(?:Total|Total Value|Operating Revenue):\s*\$?([0-9,]+\.?[0-9]*)$", text))
    payment_terms = _search(r"^Payment Terms:\s*(.+)$", text)
    summary = map_reduce_summarize(text)

    return ExtractedDocument(
        document_id=document_id,
        tenant_id=tenant_id,
        access_role=access_role,
        doc_type=doc_type,
        parties=PartyInfo(vendor=vendor, customer=customer),
        dates=DateInfo(document_date=doc_date, due_date=due_date),
        amounts=AmountInfo(currency="USD", subtotal=subtotal, tax=tax, total=total),
        payment_terms=payment_terms,
        summary=summary,
        redacted_entities=redacted,
    )


class TenantDocumentIndex:
    """In-memory tenant-isolated store supporting structured retrieval and Q&A."""

    def __init__(self) -> None:
        self._docs: dict[str, tuple[ExtractedDocument, str]] = {}

    def upsert(self, doc: ExtractedDocument, sanitized_text: str) -> None:
        self._docs[doc.document_id] = (doc, sanitized_text)

    def get(self, document_id: str, tenant_id: str, access_role: str) -> ExtractedDocument | None:
        entry = self._docs.get(document_id)
        if not entry:
            return None
        doc, _ = entry
        if doc.tenant_id != tenant_id:
            return None
        if doc.access_role != access_role and access_role != "admin":
            return None
        return doc

    def answer_question(self, question: str, tenant_id: str, access_role: str) -> dict[str, Any]:
        q_tokens = Counter(re.findall(r"[a-z0-9]+", question.lower()))
        best_score = 0.0
        best_doc: ExtractedDocument | None = None
        best_snippet = ""

        for doc, text in self._docs.values():
            if doc.tenant_id != tenant_id:
                continue
            if doc.access_role != access_role and access_role != "admin":
                continue
            for line in text.splitlines():
                line_clean = line.strip()
                if len(line_clean) < 10:
                    continue
                l_tokens = Counter(re.findall(r"[a-z0-9]+", line_clean.lower()))
                common = set(q_tokens) & set(l_tokens)
                num = sum(q_tokens[k] * l_tokens[k] for k in common)
                den = math.sqrt(sum(v * v for v in q_tokens.values())) * math.sqrt(sum(v * v for v in l_tokens.values()))
                score = (num / den) if den else 0.0
                if score > best_score:
                    best_score = score
                    best_doc = doc
                    best_snippet = line_clean

        if not best_doc or best_score < 0.15:
            return {"answer": "No authorized document context found.", "document_id": None, "score": 0.0}

        return {"answer": best_snippet, "document_id": best_doc.document_id, "score": round(best_score, 4)}
