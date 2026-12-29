# EstateAI V11 — Final Foundation QA & Correctness Pass

This pass validates the V10 hardening work and fixes correctness issues found during the review.

## Fixed

- Fixed an `after_flush` audit-hook bug where `request_id` could be referenced before assignment whenever a business entity was created/updated/deleted.
- Logout now increments `session_version`, so a previously issued token is revoked server-side rather than only deleting the browser cookie.
- Lead duplicate detection now uses a PostgreSQL transaction advisory lock to close the concurrent-create race between duplicate checking and insertion.
- Import API now rejects unsupported entity types instead of accepting arbitrary values.
- Corrected the readiness report version label to V11 and kept runtime/deployment claims explicitly honest.

## Regression coverage

- Added a logout/session-revocation regression test.
- Added an audit-hook regression test that exercises a real business write and verifies the request ID is persisted.
- Re-ran Python compilation across application and test code.
- Re-checked the Alembic graph: one head only (`aa10f2c4e6b8`).

## Deliberately not changed

- Lead scoring.
- Property matching.
- Deterministic CRM/AI tool architecture.
- Existing tenant scoping model.
- Demo seed architecture.

Full PostgreSQL runtime tests and frontend build still require an environment with the project's dependencies installed.

## V12 — Complete Product Foundation
- Added organization invitation lifecycle with hashed, expiring invitation tokens.
- Added password reset token lifecycle with session revocation and non-enumerating forgot-password response.
- Added deal CRUD foundation with tenant isolation, lifecycle transitions, and commission/closure invariants.
- Added atomic CSV/XLSX import execution with validation, plan limits, duplicate detection, and rollback-on-error.
- Added storage abstraction and stronger Office/MP4 file validation.
- Added real internal automation task execution while explicitly marking external actions as pending worker actions.
- Added AI interaction accounting for RAG and marketing generation.
- Standardized API error envelopes with request IDs.
- Fixed demo status schema response and frontend API error parsing.
- Removed remaining browser API secret assumptions and reduced frontend `any` usage in the API helper.
