# EstateAI V9 — Product Foundation Hardening

## Security
- Browser authentication moved from localStorage to an HttpOnly session cookie.
- Authorization-critical user/org state is revalidated from PostgreSQL on every authenticated request.
- Added per-user `session_version` for immediate session revocation.
- Added login and AI request rate limiting.
- Removed the browser-facing `NEXT_PUBLIC_API_ACCESS_TOKEN` pattern and the global deployment API-key gate.
- Added same-origin checks for cookie-authenticated state-changing requests.
- Added PostgreSQL same-organization FK triggers for tenant-owned relationships.

## Multi-tenancy
- Added explicit organization filters to agents, conversations, dashboard, analytics and pipeline endpoints.
- Fixed property PATCH to require authenticated organization-scoped access.
- Added organization validation when reassigning leads/users.
- Expanded global SQLAlchemy tenant criteria to product, automation, commercial and user models.

## Product integrity
- Centralized plan limits and feature entitlements.
- Enforced lead/property/knowledge/campaign/automation limits at creation boundaries.
- Enforced AI/RAG/marketing/automation/advanced-analytics feature flags.
- Import Center now reports preview/detected rows rather than claiming rows were imported before confirmation.
- Added admin user management with role/agent validation and session revocation on deactivation/password change.

## Audit / performance
- Audit records now capture before/after field changes for tracked business entities.
- Added tenant-aware composite indexes for common CRM/dashboard queries.
- Added request IDs to API responses and authentication errors.

## Frontend
- AuthGate now validates the server session instead of looking for a client-readable token.
- Logout clears the server session cookie.
- Removed hardcoded demo credentials from the login form.
- Replaced the stale placeholder home page with a product-oriented landing screen.
