---
related: limits.md
---
# Runbook

## Index degradation

If search latency exceeds 800 ms for five minutes, the on-call engineer switches traffic to the standby index. After the switch, verify data freshness and record an incident.

## Key rotation

Index access keys are rotated every 90 days. If a leak is suspected, the key is revoked immediately and access is reissued through a request.

## Post-incident review

The on-call engineer compares the request log with the index change log. If the cause is not found within an hour, the incident is handed to the service owner and recorded as unknown.
