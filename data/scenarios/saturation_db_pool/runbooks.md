# Checkout API Runbook

## Symptom: DB pool saturation
- Check db_pool_in_use approaching max; look for "DBPoolExhausted".
- First mitigation: scale out checkout-api replicas OR increase pool size (temporary).
- Reduce DB load: enable cache, shed non-critical traffic, lower concurrency.
- Verify: p95 latency and http_5xx_rate drop; db_pool_in_use stabilizes.

## Follow-ups
- Add alert on sustained db_pool_in_use > 85%
- Load test for peak traffic patterns
