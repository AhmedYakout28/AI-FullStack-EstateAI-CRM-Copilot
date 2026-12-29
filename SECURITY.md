# EstateAI Security Notes

## Authentication

The browser uses an HttpOnly `estateai_session` cookie. API clients may use the same signed credential as a Bearer token. The token is signed with HMAC-SHA256, expires, carries a unique `jti`, and includes a per-user session version.

Authorization-critical state is revalidated from PostgreSQL on every authenticated request, so user deactivation, organization deactivation and session-version changes take effect immediately.

## Roles

- `admin`: organization-wide access and user/commercial administration.
- `manager`: organization-wide CRM access and permitted operational controls.
- `agent`: organization-scoped access with agent-level visibility where the business rule requires assignment ownership.

## Multi-tenancy

Every tenant-owned record carries `organization_id`. Protection is defense-in-depth:

1. Route/service queries explicitly scope by organization.
2. SQLAlchemy applies global tenant criteria to tenant-owned models.
3. PostgreSQL triggers reject cross-organization foreign-key relationships.
4. Integration tests exercise negative cross-tenant access.

Frontend filtering is never treated as a security boundary.

## Browser security

Access tokens are not stored in localStorage. State-changing cookie-authenticated requests are checked against configured allowed origins. CORS uses explicit origins rather than wildcards.

## Rate limiting

Login attempts and AI requests have dependency-free per-process limits. A distributed deployment should replace these with Redis-backed limiting without changing authorization semantics.

## Uploads

Uploads use organization-specific random storage keys and strict size/extension allow-lists. Production should add magic-byte validation, malware scanning and private object storage before accepting untrusted customer files at scale.

## Demo safety

Demo records are marked `is_demo=true`, and destructive demo administration requires an authenticated admin plus the explicit demo flag. Production disables demo administration and automatic demo seeding.

## Secrets

Never commit `.env` or production secrets. Production startup rejects the default development secret and requires explicit CORS configuration. Browser builds must never contain private API keys.
