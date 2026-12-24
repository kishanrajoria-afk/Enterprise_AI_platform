# Phase 3 — Knowledge Bases (RAG Pipeline) & Encrypted Data Integration

## Goal
Replace the generic CRUD scaffolding in [`backend/app/features/knowledge_bases/`](../../backend/app/features/knowledge_bases/) and [`backend/app/features/data_integration/`](../../backend/app/features/data_integration/) with a real, multi-tenant **Retrieval-Augmented Generation (RAG) pipeline** and **encrypted enterprise datasource/datasink connectors**.

---

## Swappable Design Boundaries

```python
# backend/app/features/knowledge_bases/ports.py
from typing import Any, Protocol


class DocumentExtractorPort(Protocol):
    supported_mime_types: set[str]
    def extract_text(self, content: bytes, filename: str, content_type: str) -> list[dict[str, Any]]: ...


class ChunkerPort(Protocol):
    def chunk(self, pages: list[dict[str, Any]], chunk_size: int, overlap: int) -> list[dict[str, Any]]: ...


class VectorStorePort(Protocol):
    def upsert_chunks(self, tenant_id: str, kb_id: str, chunks: list[dict[str, Any]]) -> None: ...
    def query(
        self,
        tenant_id: str,
        kb_id: str,
        query_embedding: list[float],
        query_text: str,
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]: ...
    def delete_document(self, tenant_id: str, kb_id: str, document_id: str) -> None: ...
```

- **Vector Store Adapter**: Defaults to `PgVectorStoreAdapter` inside existing PostgreSQL 17 (`VECTOR_STORE_BACKEND=pgvector`), with `SqliteFallbackVectorStore` for local/unit tests. Can be swapped later to Qdrant, Milvus, or an in-house vector engine without changing API routes, ingestion workers, or `kb_retrieve` agent tools.
- **Document Extractor Adapter**: Starts with `StandardTextExtractor` (PDF, Markdown, TXT, CSV, JSON); swappable to Docling/Unstructured or an in-house OCR service via `DOC_EXTRACTOR_BACKEND`.

---

## Proposed Changes

### 1. Database Schema & Migration (`backend/alembic/versions/`)
Create a new Alembic migration adding:
- PostgreSQL `CREATE EXTENSION IF NOT EXISTS vector;` (skipped gracefully on SQLite).
- **`kb_documents`** table:
  - `id`, `tenant_id`, `kb_id`, `project_id`, `storage_object_id` (FK to S3 metadata), `filename`, `status` (`pending | indexing | ready | failed`), `chunk_count`, `error_message`, `embedding_model_id`, `created_at`, `updated_at`.
- **`kb_chunks`** table:
  - `id`, `tenant_id`, `kb_id`, `document_id`, `chunk_index`, `content`, `metadata_json` (page/section), `embedding` (`VECTOR(1536)` on Postgres, `JSON` on SQLite), HNSW cosine index on `(embedding vector_cosine_ops)` + B-tree index on `(tenant_id, kb_id)`.

### 2. Knowledge Base API & Async Ingestion Worker (`knowledge_bases/`)
- **New Endpoints** (keeping existing `/knowledge-bases` CRUD backward compatible):
  - `POST /api/v1/knowledge-bases/{kb_id}/documents` (`knowledge_bases:write`) — Links an uploaded file (`storage_object_id` from `/api/v1/storage`) to the KB and publishes an ingestion job to RabbitMQ/SQL queue.
  - `GET /api/v1/knowledge-bases/{kb_id}/documents` (`knowledge_bases:read`) — Lists document indexing status, chunk counts, and errors.
  - `DELETE /api/v1/knowledge-bases/{kb_id}/documents/{doc_id}` (`knowledge_bases:write`) — Removes document and deletes its vectors via `VectorStorePort`.
  - `POST /api/v1/knowledge-bases/{kb_id}/query` (`knowledge_bases:read`) — Generates query embedding via `LLMGatewayPort`, runs hybrid vector + keyword search scoped strictly by `tenant_id` & `kb_id`, and returns ranked chunks with document/page citations.
- **Worker Ingestion Pipeline**:
  - Downloads object bytes from SeaweedFS/S3 (`app.core.object_storage`), extracts text, splits into overlapping chunks, batches embedding requests, and upserts to `VectorStorePort` inside a single transaction.

### 3. Encrypted Data Integration Connectors (`data_integration/`)
- Reuse `model_governance/crypto.py` (Fernet + `CREDENTIAL_ENCRYPTION_KEY` + rotation support) so datasource/datasink secrets (`connection_string`, `api_token`, `aws_secret_access_key`) are encrypted at rest and never returned in list/read APIs.
- Add `POST /api/v1/datasources/{id}/test` (`datasources:write`) to verify connectivity (S3 bucket list, PostgreSQL read-only ping, HTTPS API check with SSRF guardrails).
- Ensure `POST /api/v1/model-governance/credentials/rotate-encryption-key` also rewraps encrypted datasource/datasink credentials.

---

## Verification Plan
- **Unit Tests**:
  - Chunking boundary tests (overlap, empty files, oversized lines).
  - `VectorStorePort` contract test suite passing against both `SqliteFallbackVectorStore` and `PgVectorStoreAdapter`.
- **Integration Tests**:
  - Upload sample Markdown/PDF via `/storage`, attach to KB, trigger worker ingestion, query via `/knowledge-bases/{id}/query`, and verify cross-tenant query isolation returns `404`.
  - Verify datasource credential encryption at rest, masked hint response, and key rotation rewrapping.
- **Commands**:
  ```powershell
  Set-Location backend
  python -m alembic upgrade head
  python -m pytest tests/unit tests/integration -k "knowledge or storage or data_integration" -q
  ```
