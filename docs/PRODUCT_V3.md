# EstateAI Product V3

This build adds the commercial product layer on top of the existing Alexandria resale CRM.

## Included

- Arabic/English switching with RTL/LTR layout direction.
- Light/Dark/System theme preference.
- Collapsible desktop sidebar.
- Marketing AI Studio using OpenRouter with `openrouter/free` as the default model.
- Lead-source integration registry for Property Finder, Bayut, Dubizzle, Aqarmap, Meta/Facebook, Instagram, TikTok, WhatsApp and website forms.
- Compliant connector architecture: official APIs, webhooks, approved feeds and imports; no scraping bypasses.
- Import Center with CSV/JSON/TXT handling and a safe file-storage boundary for future XLSX/PDF workers.
- Property media upload with organization isolation.
- Knowledge Base upload for PDF/DOCX/TXT/CSV/JSON and chunked retrieval (RAG foundation).
- Organization-scoped knowledge retrieval with source/chunk references.
- Marketing campaigns and AI content drafts stored as auditable drafts.
- Budget outputs are estimates, never claimed as actual ad-platform spend.

## Production notes

The UI and API boundaries are intentionally designed so provider credentials stay server-side. External portal/social publishing should be enabled only through approved provider APIs/webhooks/feeds. The current RAG retriever is a deterministic lexical baseline; a pgvector/embedding adapter can replace the retriever without changing the knowledge API.

Final domain, TLS, managed object storage, monitoring, billing provider and production server deployment are intentionally deferred.
