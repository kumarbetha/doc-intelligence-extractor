# Architecture Notes

- **Strict Schema Validation:** All extractions pass through Pydantic models (`ExtractedDocument`) enforcing `parties`, `dates`, `amounts`, and `payment_terms`.
- **Map-Reduce Summarization:** Long documents are chunked into fixed-size segments (`SUMMARY_CHUNK_CHARS`), summarized per chunk, and reduced into a concise executive digest.
- **Tenant & Role Isolation:** Every document carries `tenant_id` and `access_role`; reads and Q&A queries enforce both predicates before returning content.
- **Evaluation Harness:** `eval/run_eval.py` reports per-field accuracy across labeled invoices, contracts, and financial statements.
