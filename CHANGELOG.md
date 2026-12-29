# Changelog

## EstateAI Hardened v1

- Fixed demo reset/regeneration so only `is_demo=True` records are deleted.
- Made demo seeding opt-in instead of automatic on container startup.
- Added production configuration validation for secrets and demo flags.
- Added production deployment API access gate using `X-API-Key`.
- Restricted production CORS to configured origins.
- Added common security response headers and database readiness endpoint.
- Fixed OpenRouter retry configuration and JSON serialization of grounded tool results.
- Added foreign-key validation for lead, property, and task creation/update paths.
- Added frontend API timeout, normalized API errors, optional API-key header support, and DELETE helper.
- Added frontend smoke test and GitHub Actions CI configuration.
- Added `.gitignore`, Docker ignore files, and security documentation.

## V9 Product Foundation Hardening

- Replaced browser localStorage bearer-token storage with an HttpOnly session cookie.
- Added database-backed session revocation and per-request user/organization validation.
- Added login/AI rate limiting and same-origin protection for cookie-authenticated writes.
- Added cross-tenant PostgreSQL integrity triggers and expanded tenant-scoped ORM criteria.
- Fixed property update authorization and explicitly scoped agent/conversation/analytics/dashboard/pipeline APIs.
- Added admin user lifecycle management and organization resource entitlements/limits.
- Added richer before/after audit metadata and tenant-aware performance indexes.
- Corrected import reporting so previewed rows are not reported as imported before confirmation.
- Removed stale demo credentials/placeholder home-page copy from the frontend.

## V10 — Business Integrity & Enterprise Hardening
- Locked self-service plan/feature escalation until subscription state is authoritative.
- Hardened task ownership, lead lifecycle transitions, duplicate contacts, uploads, RAG resource limits, and audit request IDs.
- Added DB business constraints/indexes and uniqueness guarantees.
- Added pure business-integrity regression tests.
