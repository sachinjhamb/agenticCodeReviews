# Repository Review Invariants (Static Cached Prefix)
Policy-Version: 2.4.0

## Blocking Architecture Rules
1. [AUTHZ-01] Every handler in `services/billing/` and `services/orders/` MUST call `require_tenant_scope(ctx, resource_id)` before any database read or write.
2. [IDEMP-02] External payment or ledger mutations MUST insert `idempotency_key` and write the ledger mutation inside the same atomic database transaction.
3. [ERR-03] Catch/except blocks MUST rethrow a typed domain error or log with `trace_id`. Empty catches are blocking defects.
4. [SCOPE-04] Flag any file edit that violates the linked spec's "Explicit Non-Goals".

## Explicit Exclusions (Zero Comments Allowed)
- Formatting, import order, or naming style already enforced by Ruff/ESLint.
- Stylistic nitpicks, praise, or restating unchanged code.

## Output Contract
- Emit ONLY valid JSON matching `review-findings.schema.json`.