"""Tests for classification, strict schema extraction, PII redaction, and tenant isolation."""

from src.pipeline import TenantDocumentIndex, extract_structured_fields


def test_invoice_extraction_and_pii_redaction() -> None:
    sample = (
        "Invoice #: INV-1\n"
        "Vendor: Acme Corp\n"
        "Bill To: Beta LLC\n"
        "Date: 2026-04-01\n"
        "Due Date: 2026-05-01\n"
        "Total: $500.00\n"
        "Payment Terms: Net 30\n"
        "Email: ap@acme-example.com\n"
    )
    doc = extract_structured_fields("inv-1", sample, tenant_id="tenant-a")
    assert doc.doc_type == "invoice"
    assert doc.parties.vendor == "Acme Corp"
    assert doc.amounts.total == 500.0
    assert doc.payment_terms == "Net 30"
    assert doc.redacted_entities["EMAIL"] == 1


def test_tenant_and_role_isolation() -> None:
    idx = TenantDocumentIndex()
    doc = extract_structured_fields("doc-1", "Vendor: Acme\nTotal: $100", tenant_id="tenant-a", access_role="finance")
    idx.upsert(doc, "Vendor: Acme\nTotal: $100")

    assert idx.get("doc-1", tenant_id="tenant-b", access_role="admin") is None
    assert idx.get("doc-1", tenant_id="tenant-a", access_role="analyst") is None
    assert idx.get("doc-1", tenant_id="tenant-a", access_role="finance") is not None
    assert idx.get("doc-1", tenant_id="tenant-a", access_role="admin") is not None
