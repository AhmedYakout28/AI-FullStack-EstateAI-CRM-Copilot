# EstateAI V6 — Grounded AI & RAG

## Added
- Organization-isolated knowledge retrieval service.
- RAG Ask endpoint that retrieves first, then optionally uses OpenRouter for a grounded answer.
- Visible citations with document title, filename and chunk index.
- Prompt-injection boundary: uploaded document text is explicitly treated as untrusted data.
- Knowledge document versioning and deletion.
- OpenRouter remains optional: retrieval fallback works without an API key.
- AI Copilot audit now records organization ownership correctly.
- Copilot CRM tools are organization-scoped.
- Knowledge intent can route to the knowledge retrieval tool.
- Import Center adds XLSX preview support and avoids exposing absolute storage paths.
- Property media uploads verify tenant ownership.

## Retrieval approach
V6 ships a dependency-light lexical relevance retriever (term frequency, inverse-document frequency, overlap and phrase bonus). It is a valid grounded RAG path and does not require a paid embedding API. A future pgvector embedding adapter can be added without changing the RAG API contract.
