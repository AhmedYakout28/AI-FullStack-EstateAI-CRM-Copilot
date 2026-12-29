# EstateAI V7 — Marketing Intelligence & Automation

## Marketing intelligence
- Campaign metric ingestion with deterministic CPL, CPQL, cost-per-viewing, cost-per-deal and ROAS calculations.
- Organization-isolated campaign intelligence summary.
- Marketing workspace now combines AI creative generation with measurable campaign outcomes.
- AI marketing remains OpenRouter-only and grounded in selected property facts.
- Budget suggestions are explicitly treated as estimates, never actual platform pricing.

## Automation engine
- Organization-owned automation rules and durable execution audit.
- Initial safe triggers: hot lead not contacted, overdue follow-up; schema prepared for property/deal/campaign events.
- Allowed action vocabulary prevents arbitrary execution.
- Daily idempotency keys prevent duplicate runs for the same rule/entity.
- V7 deliberately queues/logs internal actions and drafts; it does not auto-send external messages or auto-publish ads.

## Verification
- Python compilation: PASS
- Frontend smoke checks: PASS
- ZIP integrity: PASS
