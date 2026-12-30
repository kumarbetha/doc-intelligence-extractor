"""Unit tests for document classification and map-reduce summarization."""

from src.pipeline import classify_document, map_reduce_summarize


def test_classify_document_types() -> None:
    assert classify_document("Invoice #: INV-100\nBill To: Demo Corp") == "invoice"
    assert classify_document("Master Services Agreement\nEffective Date: 2026-01-01") == "contract"
    assert classify_document("Income Statement\nOperating Revenue: $100,000") == "financial_statement"
    assert classify_document("Random memo without keywords") == "unknown"


def test_map_reduce_summarize_handles_empty_and_multi_chunk_text() -> None:
    assert map_reduce_summarize("   ") == ""
    long_text = (
        "First key clause states annual renewal terms for all enterprise accounts. "
        + ("Additional supporting detail. " * 60)
        + "Final clause covers thirty-day written termination notice requirements."
    )
    summary = map_reduce_summarize(long_text, chunk_chars=300)
    assert len(summary) > 0
    assert "First key clause" in summary
