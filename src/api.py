"""FastAPI service for multi-tenant document upload, strict JSON extraction, and Q&A."""

from typing import Any

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from pydantic import BaseModel

from src.pii import redact_pii
from src.pipeline import TenantDocumentIndex, extract_structured_fields
from src.schemas import ExtractedDocument

app = FastAPI(
    title="AI Document Intelligence Extractor",
    version="0.1.0",
    description="Classification, strict JSON extraction, map-reduce summarization, and tenant-isolated Q&A.",
)

index = TenantDocumentIndex()


class QueryRequest(BaseModel):
    question: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/documents/extract", response_model=ExtractedDocument)
async def extract_document(
    file: UploadFile = File(...),
    document_id: str = Form(...),
    access_role: str = Form("analyst"),
    x_tenant_id: str = Header(..., alias="X-Tenant-Id"),
) -> ExtractedDocument:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")
    raw_bytes = await file.read()
    raw_text = raw_bytes.decode("utf-8", errors="ignore")

    extracted = extract_structured_fields(
        document_id=document_id,
        raw_text=raw_text,
        tenant_id=x_tenant_id,
        access_role=access_role,
    )
    sanitized_text, _ = redact_pii(raw_text)
    index.upsert(extracted, sanitized_text)
    return extracted


@app.get("/documents/{document_id}", response_model=ExtractedDocument)
def get_document(
    document_id: str,
    x_tenant_id: str = Header(..., alias="X-Tenant-Id"),
    x_user_role: str = Header("analyst", alias="X-User-Role"),
) -> ExtractedDocument:
    doc = index.get(document_id=document_id, tenant_id=x_tenant_id, access_role=x_user_role)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found or access denied.")
    return doc


@app.post("/documents/query")
def query_documents(
    payload: QueryRequest,
    x_tenant_id: str = Header(..., alias="X-Tenant-Id"),
    x_user_role: str = Header("analyst", alias="X-User-Role"),
) -> dict[str, Any]:
    return index.answer_question(
        question=payload.question,
        tenant_id=x_tenant_id,
        access_role=x_user_role,
    )
