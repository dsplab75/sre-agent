# Checkout API Runbooks

## High Error Rate on Checkout API

**Severity**: P1 - Revenue Impacting

### Symptoms
- Error rate exceeds 5% on checkout-api endpoints
- Customers receiving 500 errors during checkout
- PagerDuty alert: checkout-api-error-rate-critical

### Diagnostic Steps
1. Check recent deployments: kubectl rollout history deployment/checkout-api -n prod
2. Check error logs: filter for level=error in checkout-api logs
3. Check database connectivity: verify connection pool metrics
4. Check downstream dependencies: payment-gateway, inventory-service, shipping-service

### Mitigation
1. If correlated with a recent deploy: rollback immediately using kubectl rollout undo deployment/checkout-api -n prod
2. If database-related: check connection pool usage and consider restarting pods
3. If downstream dependency failure: check circuit breaker state and downstream service health

### Escalation
- Slack: #checkout-incidents
- On-call: checkout-api-oncall PagerDuty schedule
- Engineering lead: @platform-lead

## Database Connection Pool Exhaustion

**Severity**: P1 - Service Degradation

### Symptoms
- Connection pool utilization at or near 100%
- ConnectionPoolExhaustedException in logs
- Increasing p99 latency with eventual timeouts
- Gradual increase in error rate as connections are consumed

### Root Causes
1. Connection leak: Code path that acquires a connection but fails to release it (most common after deploys)
2. Slow queries: Long-running queries holding connections
3. Connection limit misconfiguration: Pool size too small for traffic volume
4. Deadlocks: Database deadlocks holding connections indefinitely

### Diagnostic Steps
1. Check pool metrics: db_connection_pool_usage should be below 80%
2. Look for leak patterns in logs: search for acquired vs released counts
3. Check for recent code changes to database access patterns
4. Query pg_stat_activity for long-running or idle connections

### Mitigation
1. If connection leak from bad deploy: Rollback the deployment
2. If slow queries: Identify and kill long-running queries
3. Temporary relief: Restart pods to reset connection pools (but leak will recur)
4. Long-term fix: Ensure all code paths use try-with-resources or context managers for DB connections

### Prevention
- Code review checklist: verify all DB connections are properly closed in error paths
- Add connection pool leak detection in CI/CD pipeline
- Set up alerts on connection pool utilization > 80%

## Circuit Breaker Activation

**Severity**: P2 - Partial Service Degradation

### Symptoms
- CircuitBreakerOpen errors in logs
- Requests being fast-failed without reaching downstream service
- Error rate spike followed by plateau (circuit breaker limiting blast radius)

### Diagnostic Steps
1. Identify which circuit breaker opened (check span field in logs)
2. Check the underlying service that triggered the circuit breaker
3. Review error threshold configuration

### Mitigation
1. Fix the underlying issue causing failures
2. Circuit breaker will automatically transition to HALF-OPEN and test recovery
3. If urgent: manually reset circuit breaker via admin endpoint /admin/circuit-breaker/reset

## Deployment Rollback Procedure

### When to Rollback
- Error rate exceeds 10% within 5 minutes of deploy
- P99 latency increases by more than 5x
- Any customer-facing 500 errors correlated with deploy
- Connection pool or resource exhaustion correlated with deploy

### Rollback Steps
1. Confirm the bad deploy version: kubectl get deployment checkout-api -n prod -o jsonpath='{.spec.template.spec.containers[0].image}'
2. Initiate rollback: kubectl rollout undo deployment/checkout-api -n prod
3. Monitor rollback progress: kubectl rollout status deployment/checkout-api -n prod
4. Verify recovery: check error rate, latency, and connection pool metrics
5. Notify team in #checkout-incidents with rollback details

### Post-Rollback
- Do NOT re-deploy the bad version
- Create incident ticket with root cause analysis
- Fix the issue in a new version and test thoroughly before re-deploying
