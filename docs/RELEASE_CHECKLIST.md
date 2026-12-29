# EstateAI Professional v1 — Release Checklist

## Completed in this pass

- Organization/company tenancy foundation
- Signed bearer authentication
- Admin / Manager / Agent roles
- Server-side organization scoping
- Agent-level visibility for assigned CRM records
- Demo reset/regeneration scoped to the authenticated organization
- Business audit log hooks
- Production secret/CORS validation
- Production-oriented Docker startup (no reload, no automatic seed)
- Frontend login/session gate and logout

## Required on the deployment machine before a real production release

```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
python -m app.seed
pytest -q
ruff check .
black --check .
mypy app

cd ../frontend
npm ci
npm run lint
npm run build
npm test
```

Then perform a manual browser pass covering login, role behavior, lead/property CRUD, demo reset, AI fallback, and logout.

The included demo credentials are for local/demo use only and must be changed or disabled for any customer deployment.
