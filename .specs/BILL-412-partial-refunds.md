# BILL-412: Partial Invoice Refunds
- **Owner:** @priya-billing
- **Risk Tier:** Tier 3 (Billing & State Mutation)

## Acceptance Criteria
1. `process_refund(ctx, invoice_id, amount_cents, idempotency_key)` accepts partial amounts where `0 < amount_cents <= invoice.refundable_balance`.
2. Rejects duplicate `idempotency_key` with HTTP 409 without double-crediting.
3. Enforces tenant ownership via `require_tenant_scope(ctx, invoice_id)` prior to any DB read.

## Explicit Non-Goals
- Do NOT alter tax recalculation logic in `services/billing/tax_engine.py`.
- Do NOT modify database column types or drop legacy refund fields.