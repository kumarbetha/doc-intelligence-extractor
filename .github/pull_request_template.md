## Summary
- What changed and why?

## Checklist
- [ ] No secrets or proprietary documents added
- [ ] Tenant isolation, RBAC, and PII redaction remain intact
- [ ] Strict JSON schema (`parties`, `dates`, `amounts`, `payment_terms`) validated
- [ ] Field-level accuracy eval passes (`python -m eval.run_eval`)
