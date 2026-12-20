# Doc Intelligence Extractor

FastAPI document processing pipeline for invoices, contracts, and financial statements with strict JSON schemas, map-reduce summarization, tenant isolation, and field-level accuracy evaluation.

![Status](https://img.shields.io/badge/status-active-brightgreen) ![License](https://img.shields.io/badge/license-MIT-blue) ![CI](https://github.com/kumarbetha/doc-intelligence-extractor/actions/workflows/ci.yml/badge.svg)

## Overview

Processing heterogeneous business documents (invoices, MSAs, financial statements) into downstream ERP or analytics workflows fails when LLMs return inconsistent JSON or leak data across tenants. This pipeline classifies uploaded documents, redacts PII, extracts strictly typed Pydantic schemas (`parties`, `dates`, `amounts`, `payment_terms`), produces map-reduce summaries, and supports tenant-isolated Q&A. Every change is gated by a field-by-field labeled evaluation script using synthetic sample documents.

## Live Demo & Screenshots

- **One-Click Cloud Deploy (FastAPI + Docker):** [![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/kumarbetha/doc-intelligence-extractor) (uses `render.yaml` with `LLM_PROVIDER=mock`, health check `/health`, and Swagger UI at `/docs`).
- **Interactive API Docs (local/container):** `http://localhost:8001/docs`

```mermaid
flowchart LR
  Upload["Upload (Invoice / Contract / Financial Statement)"] --> Redact["PII Redaction"]
  Redact --> Classify["Document Classifier"]
  Classify --> Extract["Strict JSON Extractor (Pydantic)"]
  Classify --> Summary["Map-Reduce Summarizer"]
  Extract --> Store["Tenant + RBAC Document Index"]
  Summary --> Store
  Store --> QA["Tenant-Isolated Q&A Endpoint"]
  Extract --> Eval["eval/run_eval.py (Field-Level Accuracy)"]
```

## Tech Stack

- **API & Validation:** Python 3.11, FastAPI, Pydantic v2, Uvicorn
- **Extraction & OCR:** Template-driven extraction, `pypdf`, `pytesseract` (OCR hook for scanned files), optional OpenAI / Azure OpenAI structured outputs
- **Security:** Pre-LLM PII redaction (`EMAIL`, `SSN`, `PHONE`, `BANK_ACCT`), `X-Tenant-Id` and `X-User-Role` isolation
- **DevOps & Eval:** Docker, Docker Compose, GitHub Actions CI, `pytest`, `ruff`, field-level labeled accuracy harness

## Key Features & Engineering Decisions

- **Strict JSON Output Contracts:** Every response conforms to `ExtractedDocument` (`parties`, `dates`, `amounts`, `payment_terms`) preventing schema drift in downstream consumers (`src/schemas.py`).
- **Map-Reduce Summarization:** Splits long contracts and statements into bounded chunks (`SUMMARY_CHUNK_CHARS`), summarizes each chunk independently, and reduces them into a concise digest (`src/pipeline.py`).
- **Multi-Tenant & Role Isolation:** Enforces both `tenant_id` and `access_role` predicates on every document read and Q&A retrieval (`src/api.py`, `src/pipeline.py`).
- **Field-by-Field Evaluation:** Measures exact match accuracy per nested JSON field (`doc_type`, `parties.vendor`, `dates.due_date`, `amounts.total`, `payment_terms`) against labeled fixtures.

## Evaluation & Outcomes

`python -m eval.run_eval --min-accuracy 0.90` evaluates 18 labeled fields across [`eval/labeled_dataset.json`](eval/labeled_dataset.json) (synthetic invoice, contract, and financial statement fixtures):

| Metric | CI Gate | Scope |
| :--- | :--- | :--- |
| **Overall Field Accuracy** | >= 0.90 | All nested schema fields across 3 document types |
| **Per-Field Breakdown** | Reported as JSON | `doc_type`, `parties.*`, `dates.*`, `amounts.total`, `payment_terms` |

## Getting Started

```bash
git clone https://github.com/kumarbetha/doc-intelligence-extractor.git
cd doc-intelligence-extractor
cp .env.example .env
pip install -r requirements.txt
pytest -v
python -m eval.run_eval
uvicorn src.api:app --port 8001 --reload
```

Or with Docker:
```bash
docker compose up --build
```

## Project Structure

```text
doc-intelligence-extractor/
├── .github/
│   ├── ISSUE_TEMPLATE/bug_report.yml
│   ├── workflows/ci.yml
│   └── pull_request_template.md
├── docs/architecture.md
├── eval/
│   ├── labeled_dataset.json
│   └── run_eval.py
├── sample_data/
│   ├── contract_sample.txt
│   ├── financial_statement_sample.txt
│   └── invoice_sample.txt
├── src/
│   ├── api.py
│   ├── pii.py
│   ├── pipeline.py
│   └── schemas.py
├── tests/test_extractor.py
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── pyproject.toml
└── requirements.txt
```

## What I Learned

- Field-level evaluation catches subtle regressions (like currency/comma parsing or date normalization) that overall document accuracy hides.
- Enforcing `tenant_id` and `access_role` headers at the index layer keeps Q&A safe across multi-tenant uploads.
- Separating PII redaction from extraction lets downstream systems store audit-ready summaries without exposing contact or account identifiers.
